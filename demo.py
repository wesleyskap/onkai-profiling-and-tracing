import time
from tracer import Tracer

def my_target_function():
    print("Executando my_target_function...")
    time.sleep(0.05)
    return "ok"

def my_failing_function():
    print("Executando my_failing_function...")
    raise RuntimeError("Falha intencional")

if __name__ == "__main__":
    tracer = Tracer()
    tracer.start()

    my_target_function()

    try:
        my_failing_function()
    except RuntimeError:
        pass

    tracer.stop()
    time.sleep(0.2)
    tracer.report()
