# pypad

A WebRTC-based local network touchpad. It allows you to use your smartphone's touchscreen as a multi-touch trackpad.

## Requirements

- Python 3.8 or newer

### Privileges Warning

Operating systems require administrative privileges for scripts simulating OS-level mouse pointer behaviors globally. If not run with administrative privileges:

1. The mouse cursor may fail to register inputs or move when other elevated windows (such as a Terminal, CMD, or Task Manager) are in focus.
2. The virtual controller might fail to inject input commands entirely depending on your system's security settings.

## Installation & Execution

### Linux & macOS

1. Navigate to the project directory in your terminal.
2. Set execute permissions on the helper script:
   ```bash
   chmod +x run.sh
   ```
3. Execute the launcher script with administrative privileges using `sudo`:
   ```bash
   sudo ./run.sh
   ```

The script will automatically check for root permissions, set up your virtual environment, update pip, install the dependencies from `requirements.txt`, and run the server.

### Windows

1. Double-click the `run.bat` file.
2. The script will automatically prompt a Windows User Account Control (UAC) dialog requesting to run CMD as Administrator. Accept the prompt.

The batch file will automatically handle the administrative privileges check, create the virtual environment, install `requirements.txt`, and start the pypad server.

## License

This project is licensed under the **MIT License** - see the [LICENSE](LICENSE) file for details.
