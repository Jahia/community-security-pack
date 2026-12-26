import {expectedVersions, uploadPackage, waitForVersions} from '../support/pack';

/** The installation: with the Modules screen, or with provisioning.yaml before the specs run. */
describe('Community Security Pack: installation', () => {
    const isPackage = Cypress.env('INSTALL_WITH') === 'package';

    if (isPackage) {
        it('installs from the Modules screen', () => {
            uploadPackage();
        });
    }

    it('starts every module at the version of pom.xml', () => {
        expectedVersions().then(expected => {
            expect(Object.keys(expected), 'modules of pom.xml').to.have.length.greaterThan(0);
            waitForVersions(expected);
        });
    });
});
