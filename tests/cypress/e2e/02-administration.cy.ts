/** The administration screens that the modules of the pack add. A screen that does not load has no heading. */
describe('Community Security Pack: administration screens', {testIsolation: false}, () => {
    // Jahia loads the interface of every module on the first visit after the installation.
    const FIRST_VISIT_MS = 60000;
    // The menu Security copies the entry of each screen, except the two screens of module-management-community
    // and the one of content-reports-react.
    const NOT_IN_MENU = ['module-management-community', 'server-status-community', 'contentReportReact-accessReview'];
    const CATEGORIES = ['securityMenuAccess', 'securityMenuAlerts', 'securityMenuProtection'];
    const SCREENS = [
        {key: 'bruteForceLoginProtection', heading: 'Brute Force Login Protection'},
        {key: 'clamavFilter', heading: 'ClamAV Antivirus Settings'},
        {key: 'content-integrity', heading: 'Content Integrity'},
        {key: 'contentReportReact-accessReview', heading: 'Access review of the server'},
        {key: 'hardeningReport', heading: 'Hardening report'},
        {key: 'jahia-sudo-settings', heading: 'Sudo settings'},
        {key: 'jcrAccountCreationNotification', heading: 'JCR Account Creation Notification Settings'},
        {key: 'mfa-extensions-settings', heading: 'MFA Community - global configuration'},
        {key: 'module-management-community', heading: 'Modules management'},
        {key: 'server-status-community', heading: 'Server status'},
        {key: 'rootLoginNotification', heading: 'Root Login Notification Settings'},
        {key: 'securityEventLog', heading: 'Security event log'},
        {key: 'securityUpdates', heading: 'Security updates'},
        {key: 'sessionManager', heading: 'Sessions'}
    ];

    const menuLine = (key: string): Cypress.Chainable<JQuery<HTMLElement>> => cy.get(`[role="treeitem"][data-sel-role="${key}"]`);

    before(() => {
        cy.login();
    });

    SCREENS.forEach(({key, heading}) => {
        it(`opens the screen "${heading}"`, () => {
            cy.visit(`/jahia/administration/${key}`);
            cy.contains('h1, h2', heading, {timeout: FIRST_VISIT_MS}).should('be.visible');
        });
    });

    it('groups the screens in the menu "Security"', () => {
        // Jahia opens the menu on the entry of the address.
        cy.visit('/jahia/administration/security-clamavFilter');
        cy.contains('h1, h2', 'ClamAV Antivirus Settings', {timeout: FIRST_VISIT_MS}).should('be.visible');
        CATEGORIES.forEach(category => {
            menuLine(category).then(line => {
                if (line.attr('aria-expanded') === 'false') {
                    cy.wrap(line).click();
                }
            });
        });
        SCREENS.filter(({key}) => !NOT_IN_MENU.includes(key)).forEach(({key}) => {
            menuLine(`security-${key}`).should('exist');
        });
    });
});
