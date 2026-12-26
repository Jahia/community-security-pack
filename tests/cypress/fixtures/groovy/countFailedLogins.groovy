// Counts the lines of the security event log that record a failed login of the user USER_NAME. The
// module writes a line some time after the event, so the script waits for the first one.
import groovy.json.JsonSlurper

def DEADLINE_MS = 20000
def file = new File(System.getProperty("jahia.log.dir"), "security-events.log")
def slurper = new JsonSlurper()
def countFailures = {
    if (!file.exists()) {
        return 0
    }
    file.readLines("UTF-8").findAll { it.contains("USER_NAME") && it.endsWith("}") }
            .count { slurper.parseText(it).eventType == "LOGIN_FAILURE" }
}

def deadline = System.currentTimeMillis() + DEADLINE_MS
def count = countFailures()
while (count == 0 && System.currentTimeMillis() < deadline) {
    Thread.sleep(500)
    count = countFailures()
}
setResult(count)
