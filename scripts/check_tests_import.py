import importlib, traceback

try:
    m = importlib.import_module('exams.tests.test_core')
    print('IMPORTED', m.__name__)
except Exception:
    traceback.print_exc()
