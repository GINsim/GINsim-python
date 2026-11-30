
import atexit
import os
import subprocess
from subprocess import PIPE

from py4j.java_gateway import JavaGateway, GatewayParameters

import colomoto.setup_helper

__env = {}
__registered = []

class LQMProxy(object):
    java = None
    gs = None
    lqm = None
    def clear(self):
        self.java = None
        self.gs = None
        self.lqm = None

japi = LQMProxy()

# On Java 17 or later, the py4j bundled in published GINsim jars (0.10.7 in
# 3.0.0b, 0.10.9.5 in the 3.1 builds) can no longer reach the internals of
# java.util by reflection, which it needs to iterate over Java collections
# (for instance ArrayList$Itr.next()). The failure is silent on the Python
# side: every Java list iterates as empty, so biolqm registers no tool
# (biolqm.fixpoints and friends do not exist) and loaded models appear empty
# when iterating components.
# Opening java.util to the unnamed module restores the expected behaviour.
# py4j 0.10.9.7 and later do not need it, and the option is harmless there.
# JDK_JAVA_OPTIONS is read by the java launcher of JDK 9 and later, and
# ignored by Java 8, which does not need it.
_JAVA_OPENS = "--add-opens=java.base/java.util=ALL-UNNAMED"

def _java_env():
    env = dict(os.environ)
    options = env.get("JDK_JAVA_OPTIONS", "")
    if _JAVA_OPENS not in options.split():
        env["JDK_JAVA_OPTIONS"] = (options + " " + _JAVA_OPENS).strip()
    return env

def start():
    assert (not __env)
    __env["proc"] = subprocess.Popen(["GINsim", "-py"], \
                        stdout=PIPE, stdin=PIPE, stderr=PIPE, env=_java_env())
    port = int(__env["proc"].stdout.readline().strip())

    # start the gateway and return the entry point (GINsim's ScriptLauncher)
    param = GatewayParameters(port=port, auto_convert=True, auto_field=True)
    __env["gw"] = JavaGateway(gateway_parameters=param)

    japi.java = __env["gw"]
    japi.gs = __env["gw"].entry_point
    japi.lqm = japi.gs.LQM()
    for module in __registered:
        module._japi_start()

def stop():
    if not __env:
        return
    japi.clear()
    __env["gw"].shutdown()
    __env["proc"].terminate()
    __env.clear()
    for module in __registered:
        module._japi_stop()

def restart():
    stop()
    start()

def register(module):
    __registered.append(module)
    if __env:
        module._japi_start()

start()
atexit.register(stop)

