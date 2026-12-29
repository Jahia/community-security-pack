import {createSite, deleteSite} from '@jahia/cypress';
import gql from 'graphql-tag';

/** One visible effect of the modules that need no setting, or one site setting. Not every module has a test here. */
describe('Community Security Pack: protections', () => {
    describe('clamav-filter', () => {
        // The specs never contain the test string of the antivirus vendors in one piece: a real antivirus,
        // or the filter itself, would refuse the file of the spec.
        const EICAR = ['X5O!P%@AP[4\\PZX54(P^)7CC)7}$', 'EICAR-STANDARD-', 'ANTIVIRUS-TEST-FILE!$H+H*'].join('');

        const upload = (content: string) => {
            const form = new FormData();
            form.append('script', new Blob(['[]'], {type: 'application/json'}));
            form.append('file', new Blob([content]), 'upload.txt');
            return cy.request({
                method: 'POST',
                url: '/modules/api/provisioning',
                auth: {username: 'root', password: Cypress.env('SUPER_USER_PASSWORD')},
                body: form,
                failOnStatusCode: false
            }).its('status');
        };

        it('accepts a clean file', () => {
            upload('A clean file').should('eq', 200);
        });

        it('refuses a file with malware', () => {
            upload(EICAR).should('eq', 403);
        });
    });

    describe('request-safety-patch', () => {
        // Jahia 8.2.3.12 refuses many malformed addresses without the module, such as /cms/login;x=1. It
        // accepts this parameter with any value, so this answer comes from the module.
        it('refuses a theme name with unsafe characters', () => {
            const login = (theme: string) => cy.request({
                url: `/cms/login?jahia.ui.theme=${encodeURIComponent(theme)}`,
                failOnStatusCode: false
            }).its('status');

            login('default').should('eq', 200);
            login('<script>').should('eq', 400);
        });
    });

    describe('security-event-log', () => {
        it('records a failed login', () => {
            const user = `unknown${Date.now()}`;

            cy.request({
                method: 'POST',
                url: '/cms/login',
                form: true,
                body: {doLogin: true, restMode: true, username: user, password: 'wrong'},
                failOnStatusCode: false
            }).its('body').should('contain', 'unauthorized');
            cy.executeGroovy('groovy/countFailedLogins.groovy', {USER_NAME: user}).then(String).should('eq', '1');
        });
    });

    describe('hardening-report', () => {
        interface Probe {
            name: string,
            status: {health: string}
        }

        it('gives its 14 probes, with the findings that the README announces', () => {
            cy.apolloClient();
            cy.apollo({
                query: gql`query { admin { jahia { healthCheck(severity: LOW) { probes { name status { health } } } } } }`
            }).its('data.admin.jahia.healthCheck.probes').then((all: Probe[]) => {
                const probes = all.filter(({name}) => name.startsWith('Hardening'));
                expect(probes).to.have.length(14);
                // The tests run on a cluster, so ClusterOnlyModules is GREEN.
                const findings = probes.filter(({status}) => status.health !== 'GREEN').map(({name}) => name).sort();
                expect(findings).to.deep.equal([
                    'HardeningKarafSshConsole',
                    'HardeningRootDirectLogin',
                    'HardeningRootSecondFactor',
                    'HardeningSessionCookieSecure'
                ]);
            });
        });
    });

    describe('content-reports-react', () => {
        interface Account {
            path: string,
            lastLogin: string | null
        }

        const review = () => cy.apollo({
            query: gql`query {
                admin {
                    contentReportsAccessReview(refresh: true) {
                        apiTokens { total }
                        accounts(onlyUnused: false, limit: 500) { gaps { complete } rows { path lastLogin } }
                    }
                }
            }`,
            fetchPolicy: 'no-cache'
        }).its('data.admin.contentReportsAccessReview');

        /** Checks again, because the module can write the login after the answer to the browser. */
        const waitForLogin = (user: string, attempts = 6): void => {
            review().then(({accounts}) => {
                const account = accounts.rows.find(({path}: Account) => path === user);
                if (attempts > 1 && !account?.lastLogin) {
                    // The module reads its data again every 5 seconds at most.
                    // eslint-disable-next-line cypress/no-unnecessary-waiting
                    cy.wait(6000);
                    waitForLogin(user, attempts - 1);
                    return;
                }

                expect(account?.lastLogin, `last login of ${user}`).to.be.a('string');
            });
        };

        before(() => {
            cy.apolloClient();
        });

        it('reads the whole access review', () => {
            review().then(({accounts, apiTokens}) => {
                expect(accounts.gaps.complete, 'complete review').to.equal(true);
                // The value is null when Jahia does not have the module personal-api-tokens.
                expect(apiTokens, 'API tokens').to.not.equal(null);
            });
        });

        it('records a login', () => {
            cy.login();
            waitForLogin('/users/root');
        });
    });

    describe('securitytxt', () => {
        const SITE = 'securityPackSite';
        const SERVER_NAME = 'security-pack.example.com';

        before(() => {
            cy.apolloClient();
            createSite(SITE, {
                languages: 'en',
                templateSet: 'templates-system',
                serverName: SERVER_NAME,
                locale: 'en'
            });
        });

        after(() => {
            deleteSite(SITE);
        });

        it('serves the security.txt file of a site', () => {
            cy.apollo({
                mutation: gql`mutation ($siteKey: String!, $contact: String, $expires: String) {
                    securityTxt { update(siteKey: $siteKey, contact: $contact, expires: $expires) { siteKey } }
                }`,
                variables: {siteKey: SITE, contact: 'mailto:security@example.com', expires: '2099-12-31T23:59:59.000+00:00'}
            }).its('data.securityTxt.update.siteKey').should('eq', SITE);
            cy.request({url: '/.well-known/security.txt', headers: {Host: SERVER_NAME}}).then(({status, body}) => {
                expect(status).to.equal(200);
                expect(body).to.contain('Contact: mailto:security@example.com');
            });
        });
    });
});
