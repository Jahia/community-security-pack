import {getStartedModulesVersion} from '@jahia/cypress';

/** The versions of the modules, by artifactId. */
export type Versions = Record<string, string>;

const UPLOAD_LIMIT_MS = 600_000;
// Jahia builds the Modules screen on its first visit, which can take more than 10 seconds.
const SCREEN_LIMIT_MS = 120_000;
const PACKAGE = 'artifacts/community-security-pack-package.jar';

/** The modules that pom.xml pins. */
export const expectedVersions = (): Cypress.Chainable<Versions> => cy.readFile('artifacts/pom.xml').then((pom: string) => {
    const xml = new DOMParser().parseFromString(pom, 'text/xml');
    const text = (dependency: Element, tag: string): string => dependency.getElementsByTagName(tag)[0].textContent.trim();
    const dependencies = Array.from(xml.querySelectorAll('project > dependencies > dependency'));
    return Object.fromEntries(dependencies.map(item => [text(item, 'artifactId'), text(item, 'version')])) as Versions;
});

/** The started version of each module of the pack. A module that does not run is not in the result. */
export const startedVersions = (expected: Versions): Cypress.Chainable<Versions> => getStartedModulesVersion()
    .then((modules: Array<{id: string, version: string}>) => Object.fromEntries(
        modules.filter(({id}) => id in expected).map(({id, version}) => [id, version])
    ) as Versions);

/** Checks that every module runs. A module can still start just after the installation, so it checks again. */
export const waitForVersions = (expected: Versions, attempts = 12): void => {
    startedVersions(expected).then(started => {
        if (attempts > 1 && !Cypress._.isEqual(started, expected)) {
            // The time between two checks, not a guess of the time that a start takes.
            // eslint-disable-next-line cypress/no-unnecessary-waiting
            cy.wait(5000);
            waitForVersions(expected, attempts - 1);
            return;
        }

        expect(started, 'started modules').to.deep.equal(expected);
    });
};

const FRAME = 'iframe[src*="settings.manageModules"]';

const documentOf = (frame: JQuery<HTMLElement>): Document => {
    const {contentDocument} = frame.get(0) as HTMLIFrameElement;
    expect(contentDocument, 'document of the Modules screen').to.not.equal(null);
    return contentDocument as Document;
};

const uploadForm = (selector: string): Cypress.Chainable<JQuery<HTMLElement>> => cy.get(FRAME, {timeout: SCREEN_LIMIT_MS})
    .should(frame => {
        expect(documentOf(frame).readyState).to.equal('complete');
        expect(documentOf(frame).querySelector(selector), selector).to.not.equal(null);
    })
    .then(frame => cy.wrap(documentOf(frame).querySelector(selector) as HTMLElement, {log: false}));

/**
 * Uploads the package in the Modules screen, as an administrator does, and waits for the answer.
 *
 * The answer has no result messages on a cluster: distributed-sessions replaces the sessions when it
 * starts, so Jahia signs the administrator out during the upload. Check the started modules instead.
 */
export const uploadPackage = (): void => {
    cy.login();
    cy.visit('/jahia/administration/manageModules');
    uploadForm('#moduleFileUpload').selectFile(PACKAGE, {force: true});
    uploadForm('#moduleAutoStart').check({force: true});
    cy.get(FRAME).then(frame => {
        documentOf(frame).documentElement.dataset.beforeUpload = 'true';
    });
    uploadForm('#btnUpload').click();
    cy.get(FRAME, {timeout: UPLOAD_LIMIT_MS}).should(frame => {
        const {documentElement, readyState} = documentOf(frame);
        expect(documentElement.dataset.beforeUpload, 'page before the upload').to.equal(undefined);
        expect(readyState).to.equal('complete');
    });
};
