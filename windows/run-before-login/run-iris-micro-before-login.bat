@echo off
setlocal EnableExtensions

REM Request administrator privileges
fltmc >nul 2>&1
if errorlevel 1 (
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

cd /d "%~dp0"

set "LOG=%~dp0debug.log"
set "PSEXEC=%~dp0PsExec64.exe"
set "BAT_FILE=%~f0"

REM Configuration
set "NIGHT_LIGHT_EXE=%~dp0night-light.exe"
set "NIGHT_LIGHT_STRENGTH=70"
set "NIGHT_LIGHT_DISABLE_DELAY=5"
set "ENABLE_LOG=0"
set "RETRY_DELAY=1"

REM Check whether already running as SYSTEM
whoami /user | findstr /c:"S-1-5-18" >nul

if errorlevel 1 (
    if not exist "%PSEXEC%" (
        echo ERROR: PsExec64.exe not found.
        pause
        exit /b 1
    )

    echo Restarting as SYSTEM...

    "%PSEXEC%" -accepteula -nobanner -s -d cmd.exe /c ""%~f0""

    exit /b
)

REM Execute embedded PowerShell code
if "%ENABLE_LOG%"=="1" (
    powershell -NoProfile -ExecutionPolicy Bypass -Command "$raw = [IO.File]::ReadAllText($env:BAT_FILE); $marker = '# POWERSHELL_' + 'START'; $code = $raw.Substring($raw.IndexOf($marker) + $marker.Length); Invoke-Expression $code" >> "%LOG%" 2>&1
) else (
    powershell -NoProfile -ExecutionPolicy Bypass -Command "$raw = [IO.File]::ReadAllText($env:BAT_FILE); $marker = '# POWERSHELL_' + 'START'; $code = $raw.Substring($raw.IndexOf($marker) + $marker.Length); Invoke-Expression $code" >nul 2>&1
)

exit /b %errorlevel%

# POWERSHELL_START

$ErrorActionPreference = 'Stop'

$nightLight = $env:NIGHT_LIGHT_EXE
$nightStrength = [int]$env:NIGHT_LIGHT_STRENGTH
$disableDelay = [int]$env:NIGHT_LIGHT_DISABLE_DELAY
$delay = [int]$env:RETRY_DELAY

function Write-Log($message) {
    Write-Output "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss.fff')] $message"
}

Write-Output "===================================="
Write-Log "Started"
Write-Log "Directory: $(Get-Location)"
Write-Log "Identity: $([Security.Principal.WindowsIdentity]::GetCurrent().Name)"

if (-not (Test-Path -LiteralPath $nightLight)) {
    Write-Log "ERROR: night-light.exe not found."
    exit 1
}

Add-Type -TypeDefinition @'
using System;
using System.Text;
using System.Runtime.InteropServices;
using System.ComponentModel;

public static class IrisLauncher
{
    const uint TOKEN_ALL_ACCESS = 0x000F01FF;
    const uint TOKEN_ADJUST_PRIVILEGES = 0x0020;
    const uint TOKEN_QUERY = 0x0008;
    const uint SE_PRIVILEGE_ENABLED = 0x00000002;

    const uint CREATE_NO_WINDOW = 0x08000000;
    const uint STARTF_USESHOWWINDOW = 0x00000001;
    const short SW_HIDE = 0;

    const int TokenSessionId = 12;
    const int SecurityImpersonation = 2;
    const int TokenPrimary = 1;

    [StructLayout(LayoutKind.Sequential)]
    public struct LUID
    {
        public uint LowPart;
        public int HighPart;
    }

    [StructLayout(LayoutKind.Sequential)]
    public struct TOKEN_PRIVILEGES
    {
        public uint PrivilegeCount;
        public LUID Luid;
        public uint Attributes;
    }

    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    public struct STARTUPINFO
    {
        public int cb;
        public string lpReserved;
        public string lpDesktop;
        public string lpTitle;
        public uint dwX;
        public uint dwY;
        public uint dwXSize;
        public uint dwYSize;
        public uint dwXCountChars;
        public uint dwYCountChars;
        public uint dwFillAttribute;
        public uint dwFlags;
        public short wShowWindow;
        public short cbReserved2;
        public IntPtr lpReserved2;
        public IntPtr hStdInput;
        public IntPtr hStdOutput;
        public IntPtr hStdError;
    }

    [StructLayout(LayoutKind.Sequential)]
    public struct PROCESS_INFORMATION
    {
        public IntPtr hProcess;
        public IntPtr hThread;
        public uint dwProcessId;
        public uint dwThreadId;
    }

    [DllImport("kernel32.dll")]
    public static extern uint WTSGetActiveConsoleSessionId();

    [DllImport("kernel32.dll")]
    static extern IntPtr GetCurrentProcess();

    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool CloseHandle(IntPtr handle);

    [DllImport("kernel32.dll", SetLastError = true)]
    static extern uint WaitForSingleObject(
        IntPtr handle,
        uint milliseconds
    );

    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool GetExitCodeProcess(
        IntPtr process,
        out uint exitCode
    );

    [DllImport("advapi32.dll", SetLastError = true)]
    static extern bool OpenProcessToken(
        IntPtr process,
        uint access,
        out IntPtr token
    );

    [DllImport(
        "advapi32.dll",
        CharSet = CharSet.Unicode,
        SetLastError = true
    )]
    static extern bool LookupPrivilegeValue(
        string systemName,
        string name,
        out LUID luid
    );

    [DllImport("advapi32.dll", SetLastError = true)]
    static extern bool AdjustTokenPrivileges(
        IntPtr token,
        bool disableAllPrivileges,
        ref TOKEN_PRIVILEGES newState,
        uint bufferLength,
        IntPtr previousState,
        IntPtr returnLength
    );

    [DllImport("advapi32.dll", SetLastError = true)]
    static extern bool DuplicateTokenEx(
        IntPtr existingToken,
        uint access,
        IntPtr attributes,
        int impersonationLevel,
        int tokenType,
        out IntPtr newToken
    );

    [DllImport("advapi32.dll", SetLastError = true)]
    static extern bool SetTokenInformation(
        IntPtr token,
        int informationClass,
        ref uint information,
        uint informationLength
    );

    [DllImport(
        "advapi32.dll",
        CharSet = CharSet.Unicode,
        SetLastError = true
    )]
    static extern bool CreateProcessAsUserW(
        IntPtr token,
        string applicationName,
        StringBuilder commandLine,
        IntPtr processAttributes,
        IntPtr threadAttributes,
        bool inheritHandles,
        uint creationFlags,
        IntPtr environment,
        string currentDirectory,
        ref STARTUPINFO startupInfo,
        out PROCESS_INFORMATION processInformation
    );

    static string Error(string operation)
    {
        int error = Marshal.GetLastWin32Error();

        return operation + " failed: " +
            error + " (" +
            new Win32Exception(error).Message + ")";
    }

    public static string EnablePrivilege(string privilege)
    {
        IntPtr token = IntPtr.Zero;

        try
        {
            if (!OpenProcessToken(
                GetCurrentProcess(),
                TOKEN_ADJUST_PRIVILEGES | TOKEN_QUERY,
                out token))
            {
                return Error("OpenProcessToken");
            }

            LUID luid;

            if (!LookupPrivilegeValue(
                null,
                privilege,
                out luid))
            {
                return Error("LookupPrivilegeValue");
            }

            TOKEN_PRIVILEGES tp = new TOKEN_PRIVILEGES();

            tp.PrivilegeCount = 1;
            tp.Luid = luid;
            tp.Attributes = SE_PRIVILEGE_ENABLED;

            bool result = AdjustTokenPrivileges(
                token,
                false,
                ref tp,
                0,
                IntPtr.Zero,
                IntPtr.Zero
            );

            int error = Marshal.GetLastWin32Error();

            if (!result || error != 0)
            {
                return privilege + " failed: " +
                    error + " (" +
                    new Win32Exception(error).Message + ")";
            }

            return privilege + " enabled";
        }
        finally
        {
            if (token != IntPtr.Zero)
                CloseHandle(token);
        }
    }

    public static string Launch(
        uint session,
        string desktop,
        string exe,
        string arguments
    )
    {
        IntPtr token = IntPtr.Zero;
        IntPtr primary = IntPtr.Zero;

        try
        {
            if (!OpenProcessToken(
                GetCurrentProcess(),
                TOKEN_ALL_ACCESS,
                out token))
            {
                return Error("OpenProcessToken");
            }

            if (!DuplicateTokenEx(
                token,
                TOKEN_ALL_ACCESS,
                IntPtr.Zero,
                SecurityImpersonation,
                TokenPrimary,
                out primary))
            {
                return Error("DuplicateTokenEx");
            }

            if (!SetTokenInformation(
                primary,
                TokenSessionId,
                ref session,
                sizeof(uint)))
            {
                return Error("SetTokenInformation");
            }

            STARTUPINFO si = new STARTUPINFO();

            si.cb = Marshal.SizeOf(typeof(STARTUPINFO));
            si.lpDesktop = desktop;
            si.dwFlags = STARTF_USESHOWWINDOW;
            si.wShowWindow = SW_HIDE;

            PROCESS_INFORMATION pi;

            StringBuilder command = new StringBuilder(
                "\"" + exe + "\" " + arguments
            );

            bool result = CreateProcessAsUserW(
                primary,
                exe,
                command,
                IntPtr.Zero,
                IntPtr.Zero,
                false,
                CREATE_NO_WINDOW,
                IntPtr.Zero,
                System.IO.Path.GetDirectoryName(exe),
                ref si,
                out pi
            );

            if (!result)
            {
                return Error("CreateProcessAsUserW");
            }

            try
            {
                uint wait = WaitForSingleObject(
                    pi.hProcess,
                    1000
                );

                uint exitCode;

                if (GetExitCodeProcess(
                    pi.hProcess,
                    out exitCode))
                {
                    return "OK | PID=" + pi.dwProcessId +
                        " | Desktop=" + desktop +
                        " | Session=" + session +
                        " | ExitCode=" + exitCode +
                        " | WaitResult=" + wait;
                }

                return "OK | PID=" + pi.dwProcessId +
                    " | Desktop=" + desktop +
                    " | Session=" + session;
            }
            finally
            {
                CloseHandle(pi.hThread);
                CloseHandle(pi.hProcess);
            }
        }
        finally
        {
            if (primary != IntPtr.Zero)
                CloseHandle(primary);

            if (token != IntPtr.Zero)
                CloseHandle(token);
        }
    }
}
'@

# Enable required SYSTEM privileges

$privileges = @(
    'SeTcbPrivilege',
    'SeAssignPrimaryTokenPrivilege',
    'SeIncreaseQuotaPrivilege'
)

foreach ($privilege in $privileges) {
    Write-Log ([IrisLauncher]::EnablePrivilege($privilege))
}

$enabledSession = $null

while ($true) {
    $session = [IrisLauncher]::WTSGetActiveConsoleSessionId()
    if ($session -eq 4294967295 -or $session -eq 0) {
        Write-Log "Console session not ready."
        Start-Sleep -Seconds $delay
        continue
    }

    $iris = Get-Process -Name 'iris','iris-mini*' -ErrorAction SilentlyContinue |
        Where-Object { $_.SessionId -eq $session }

    if ($iris) {
        Write-Log "Iris detected. Waiting $disableDelay seconds."
        Start-Sleep -Seconds $disableDelay
        Write-Log "Disabling Night Light."
        foreach ($desktop in @('winsta0\Default','winsta0\Winlogon')) {
            Write-Log ([IrisLauncher]::Launch($session, $desktop, $nightLight, 'off'))
        }
        Write-Log "Stopping watchdog."
        exit 0
    }

    if ($enabledSession -ne $session) {
        Write-Log "Enabling Night Light at $nightStrength%."
        $success = $false
        foreach ($desktop in @('winsta0\Winlogon','winsta0\Default')) {
            $result = [IrisLauncher]::Launch($session, $desktop, $nightLight, "on $nightStrength")
            Write-Log $result
            if ($result -match '^OK .*ExitCode=0(?: |$)') { $success = $true }
        }
        if ($success) { $enabledSession = $session }
    }

    Start-Sleep -Seconds $delay
}
