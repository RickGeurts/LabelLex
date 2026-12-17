/* Bundle executable for LabelLex.app.
 *
 * Embeds libpython instead of exec'ing the venv's python: an exec would make
 * the process's executable live outside the bundle, so macOS would show a
 * separate "Python" Dock tile with the rocket icon. Pointing
 * config.executable at the venv's python lets getpath find pyvenv.cfg and
 * pick up the venv's site-packages.
 */
#define PY_SSIZE_T_CLEAN
#include <Python.h>

#ifndef LABELLEX_VENV_PYTHON
#error "LABELLEX_VENV_PYTHON must be defined"
#endif
#ifndef LABELLEX_LAUNCHER
#error "LABELLEX_LAUNCHER must be defined"
#endif

int main(int argc, char **argv) {
    (void)argc;
    PyConfig config;
    PyConfig_InitPythonConfig(&config);

    PyStatus status = PyConfig_SetBytesString(&config, &config.executable, LABELLEX_VENV_PYTHON);
    if (PyStatus_Exception(status)) goto fail;

    /* Ignore Finder-supplied args (e.g. legacy -psn_*). */
    char *args[] = {argv[0], LABELLEX_LAUNCHER, NULL};
    status = PyConfig_SetBytesArgv(&config, 2, args);
    if (PyStatus_Exception(status)) goto fail;

    status = Py_InitializeFromConfig(&config);
    if (PyStatus_Exception(status)) goto fail;
    PyConfig_Clear(&config);
    return Py_RunMain();

fail:
    PyConfig_Clear(&config);
    Py_ExitStatusException(status);
}
