# Setup Notes

## Virtual Environment (venv)

The project uses a Python 3.12 virtual environment located in the `venv` directory.

### Activation on Windows

**PowerShell:**
If you encounter an error about running scripts being disabled:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```
Then activate:
```powershell
.\venv\Scripts\activate
```

**Command Prompt (cmd):**
```cmd
venv\Scripts\activate.bat
```
