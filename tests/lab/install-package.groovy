// install-package.groovy: installs the package jar the way an upload in Administration > Server
// settings > System components > Modules does. It runs the handler of that screen,
// ModuleManagementFlowHandler of the module-manager module, created and autowired by the module's
// own Spring context, as the webflow creates it. It calls installBundles, which uploadModule calls
// once it holds the file, so only the administrator check of the screen is skipped: the provisioning
// API already runs as root. The flags are the defaults of the upload form: no forced update,
// automatic start, and definitions validated (ignoreChecks false).
import org.jahia.registries.ServicesRegistry
import org.slf4j.LoggerFactory

def DIR = "/opt/cortex-provisioning"
def HANDLER = "org.jahia.modules.modulemanager.flow.ModuleManagementFlowHandler"
def MESSAGE_CONTEXT = "org.springframework.binding.message.DefaultMessageContext"
def logger = LoggerFactory.getLogger("install-package.groovy")
def fail = { String reason -> throw new IllegalStateException("install-package: ${reason}") }

def jars = new File(DIR).listFiles().findAll { it.name.endsWith("-package.jar") }
if (jars.size() != 1) {
    fail("expected one *-package.jar in ${DIR}, found ${jars*.name}")
}
def jar = jars[0]

def moduleManager = ServicesRegistry.getInstance().getJahiaTemplateManagerService().getTemplatePackageById("module-manager")
if (moduleManager?.context == null) {
    fail("the module-manager module is not started, so the Modules screen cannot install a package")
}
def context = moduleManager.context
def handler = context.classLoader.loadClass(HANDLER).getDeclaredConstructor().newInstance()
// The webflow injects the @Autowired fields of its flow variables; the module context alone does not.
def injector = new org.springframework.beans.factory.annotation.AutowiredAnnotationBeanPostProcessor()
injector.setBeanFactory(context.autowireCapableBeanFactory)
injector.processInjection(handler)
def messages = context.classLoader.loadClass(MESSAGE_CONTEXT).getConstructor(org.springframework.context.MessageSource).newInstance(context)

handler.installBundles(jar, messages, jar.name, false, true, false)

def all = messages.allMessages.toList()
all.each { logger.info("install-package: {} {}", it.severity, it.text) }
// On a standalone Jahia, the screen reports a resolution error for each cluster-only module: expected.
def clustered = org.jahia.settings.SettingsBean.getInstance().isClusterActivated()
def clusterOnly = clustered ? [] : new File(DIR, "cluster-only-modules.txt").readLines()*.trim().findAll()
def errors = all.findAll { it.severity.toString() == "ERROR" && !clusterOnly.any { id -> it.text?.contains(id) } }
if (errors) {
    fail("the Modules screen refused the package: ${errors*.text.join('; ')}")
}
if (all.isEmpty()) {
    fail("the Modules screen reported nothing, so it installed nothing")
}
setResult("install-package: ${jar.name}: " + all*.text.join(" | "))
