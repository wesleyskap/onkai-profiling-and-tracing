#include <Python.h>

static PyObject* py_fast_start(PyObject* self, PyObject* args) {
    PyObject* code_obj;
    int offset;
    if (!PyArg_ParseTuple(args, Oi, &code_obj, &offset)) {
        return NULL;
    }
    Py_RETURN_NONE;
}

static PyObject* py_fast_return(PyObject* self, PyObject* args) {
    PyObject* code_obj;
    int offset;
    PyObject* retval;
    if (!PyArg_ParseTuple(args, OiO, &code_obj, &offset, &retval)) {
        return NULL;
    }
    Py_RETURN_NONE;
}

static PyMethodDef FastCoreMethods[] = {
    {"fast_start", py_fast_start, METH_VARARGS, "Fast C callback for PY_START"},
    {"fast_return", py_fast_return, METH_VARARGS, "Fast C callback for PY_RETURN"},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef fastcoremodule = {
    PyModuleDef_HEAD_INIT,
    "fast_core",
    "C extension for low-latency sys.monitoring callbacks",
    -1,
    FastCoreMethods
};

PyMODINIT_FUNC PyInit_fast_core(void) {
    return PyModule_Create(&fastcoremodule);
}
