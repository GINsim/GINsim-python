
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

# see https://github.com/GINsim/GINsim-python/pull/24
_JAVA_OPENS = "--add-opens=java.base/java.util=ALL-UNNAMED"

def start():
    assert (not __env)

    java_opts = os.environ.get("JDK_JAVA_OPTIONS", "").split()
    if _JAVA_OPENS not in java_opts:
        environ = os.environ.copy()
        environ["JDK_JAVA_OPTIONS"] = " ".join(java_opts+[_JAVA_OPENS])
    else:
        environ = None

    __env["proc"] = subprocess.Popen(["GINsim", "-py"], \
                        stdout=PIPE, stdin=PIPE, stderr=PIPE,
                        env=environ)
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

