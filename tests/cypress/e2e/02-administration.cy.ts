/** The administration screens that the modules of the pack add. A screen that does not load has no heading. */
describe('Community Security Pack: administration screens', {testIsolation: false}, () => {
    // Jahia loads the interface of every module on the first visit after the installation.
    const FIRST_VISIT_MS = 60000;
    const SCREENS = [
        {key: 'bruteForceLoginProtection', heading: 'Brute Force Login Protection'},
        {key: 'clamavFilter', heading: 'ClamAV Antivirus Settings'},
        {key: 'content-integrity', heading: 'Content Integrity'},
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

    before(() => {
        cy.login();
    });

    SCREENS.forEach(({key, heading}) => {
        it(`opens the screen "${heading}"`, () => {
            cy.visit(`/jahia/administration/${key}`);
            cy.contains('h1, h2', heading, {timeout: FIRST_VISIT_MS}).should('be.visible');
        });
    });
});
