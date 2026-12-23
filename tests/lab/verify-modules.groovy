// verify-modules.groovy: the last step of each lab test. Every module that expected-modules.properties
// lists must be installed once at its pinned version, ACTIVE in OSGi and STARTED as a Jahia module,
// with no other version of it active. On a standalone Jahia, a module of cluster-only-modules.txt
// only has to be installed at its pinned version: it needs Hazelcast, which only a cluster has.
// The script polls until DEADLINE_MS, then throws, which fails the provisioning call. prepare.py
// writes both files from pom.xml.
import org.jahia.services.templates.ModuleVersion
import org.jahia.osgi.FrameworkService
import org.jahia.registries.ServicesRegistry
import org.osgi.framework.Bundle

def DIR = "/opt/cortex-provisioning"
def DEADLINE_MS = 180000
def fail = { String reason -> throw new IllegalStateException("verify-modules: ${reason}") }

def expected = new Properties()
new File(DIR, "expected-modules.properties").withInputStream { expected.load(it) }
if (expected.isEmpty()) {
    fail("expected-modules.properties lists no module")
}

def clustered = org.jahia.settings.SettingsBean.getInstance().isClusterActivated()
def clusterOnly = new File(DIR, "cluster-only-modules.txt").readLines()*.trim().findAll()
def skipped = clustered ? [] : clusterOnly

def bundleContext = FrameworkService.getBundleContext()
def registry = ServicesRegistry.getInstance().getJahiaTemplateManagerService().getTemplatePackageRegistry()

def check = { String id, String version ->
    def bundles = bundleContext.bundles.findAll { it.symbolicName == id }
    // Maven 2.0.0 is OSGi 2.0.0, and Maven 2.0 is OSGi 2.0.0.
    def pinned = bundles.findAll { it.version.toString() in [version, "${version}.0".toString()] }
    if (pinned.size() != 1) {
        return "${id} ${version}: ${pinned.size()} bundle(s) at that version, installed versions ${bundles*.version}"
    }
    def bundle = pinned[0]
    if (id in skipped) {
        return null
    }
    if (bundle.state != Bundle.ACTIVE) {
        return "${id} ${version}: OSGi state ${bundle.state}, not ACTIVE (${Bundle.ACTIVE})"
    }
    def others = bundles.findAll { it != bundle && it.state == Bundle.ACTIVE }
    if (others) {
        return "${id} ${version}: other active versions ${others*.version}"
    }
    def state = registry.lookupByIdAndVersion(id, new ModuleVersion(version))?.state?.state
    return state?.toString()?.equalsIgnoreCase("started") ? null : "${id} ${version}: Jahia module state ${state}"
}

// On failure only: a start attempt of a bundle that is not ACTIVE returns the error of the OSGi
// resolver, such as the requirement that no installed bundle provides.
def resolverErrors = {
    bundleContext.bundles.findAll { it.symbolicName in expected.keySet() && !(it.symbolicName in skipped) && it.state != Bundle.ACTIVE }.collect { b ->
        try {
            b.start(Bundle.START_TRANSIENT)
            "${b.symbolicName} ${b.version}: started on a new attempt"
        } catch (Exception e) {
            "${b.symbolicName} ${b.version}: ${e.message}"
        }
    }
}

def deadline = System.currentTimeMillis() + DEADLINE_MS
def problems = []
while (true) {
    problems = expected.collect { id, version -> check(id as String, version as String) }.findAll()
    if (!problems) {
        break
    }
    if (System.currentTimeMillis() >= deadline) {
        fail("after ${DEADLINE_MS.intdiv(1000)} s: ${problems.join('; ')} || resolver: ${resolverErrors().join(' || ')}")
    }
    Thread.sleep(5000)
}
def started = expected.findAll { id, version -> !(id in skipped) }
setResult("verify-modules: Jahia ${org.jahia.bin.Jahia.VERSION}, cluster ${clustered}: ${started.size()} modules ACTIVE and STARTED: " +
        started.collect { id, version -> "${id} ${version}" }.sort().join(", ") +
        (skipped ? " | installed, not started (cluster only): ${skipped.join(', ')}" : ""))
