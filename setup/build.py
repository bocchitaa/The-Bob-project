# Makes "Bob-Setup-No-API-local.exe". First run build.bat in the folder above, then this:  python setup\\build.py
# It uses the C# compiler that is part of Windows. Nothing is downloaded, and the folder data is never packed.
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import looks

HERE = Path(__file__).parent
BOB = HERE.parent
WORK = BOB / "build" / "setup"
NET = Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319")
MANIFEST = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?><assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0"><trustInfo xmlns="urn:schemas-microsoft-com:asm.v3"><security><requestedPrivileges>
<requestedExecutionLevel level="asInvoker" uiAccess="false"/></requestedPrivileges></security></trustInfo><application xmlns="urn:schemas-microsoft-com:asm.v3"><windowsSettings><dpiAware xmlns="http://schemas.microsoft.com/SMI/2005/WindowsSettings">true/pm</dpiAware>
<dpiAwareness xmlns="http://schemas.microsoft.com/SMI/2016/WindowsSettings">PerMonitorV2, PerMonitor</dpiAwareness></windowsSettings></application><compatibility xmlns="urn:schemas-microsoft-com:compatibility.v1"><application><supportedOS Id="{8e0f7a12-bfb3-4fe8-b9a5-48fd50a15a9a}"/></application></compatibility></assembly>'''


def compile(name, define, look, pictures, icon, payload, out):
    folder = WORK / name
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "page.xaml").write_text(look, encoding="utf-8")
    (folder / "app.manifest").write_text(MANIFEST, encoding="utf-8")
    for part, picture in pictures.items():
        shutil.copy(picture, folder / f"{part}.png")
    if payload is None:
        payload = folder / "payload.zip"
        zipfile.ZipFile(payload, "w").close()
    refs = ["System.dll", "System.Core.dll", "Microsoft.CSharp.dll", "System.Xaml.dll", "System.IO.Compression.dll", "System.IO.Compression.FileSystem.dll",
            r"WPF\PresentationFramework.dll", r"WPF\PresentationCore.dll", r"WPF\WindowsBase.dll"]
    done = subprocess.run([NET / "csc.exe", "/nologo", "/target:winexe", "/platform:x64", "/optimize+", "/warn:3", f"/define:{define}", f"/win32icon:{icon}", f"/win32manifest:{folder / 'app.manifest'}",
                           *(f"/reference:{NET / r}" for r in refs), f"/resource:{folder / 'page.xaml'},page.xaml", *(f"/resource:{folder / part}.png,{part}.png" for part in pictures),
                           f"/resource:{payload},payload.zip", f"/out:{out}", HERE / "Setup.cs"], capture_output=True, text=True)
    if done.stdout.strip():
        print(done.stdout)
    if done.returncode:
        sys.exit(1)


def pack(out, folder=None, files=()):
    # Dates are the same for all, so nothing about your PC is in them
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        every = [(p, p.relative_to(folder).as_posix()) for p in sorted(folder.rglob("*")) if p.is_file()] if folder else []
        for path, name in [*every, *files]:
            info = zipfile.ZipInfo(name, (2026, 12, 29, 12, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, Path(path).read_bytes())
    return out


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    picture, icon, bye = {"picture": HERE / "bob.png"}, BOB / "assets/bob.ico", WORK / "Uninstall Bob.exe"
    compile("bye", "BOB;BYE", looks.BYE, picture, icon, None, bye)
    code = subprocess.run(["git", "-C", BOB, "ls-files"], capture_output=True, text=True, check=True).stdout.splitlines()  # only what is in git
    source = pack(WORK / "source-code.zip", files=[(BOB / f, "Bob/" + f) for f in code])
    inside = pack(WORK / "payload.zip", BOB / "dist/BOB", [(bye, "Uninstall Bob.exe"), (BOB / "NOTICE.txt", "NOTICE.txt"), (BOB / "LICENSE", "LICENSE.txt"), (source, "source-code.zip"), (BOB / "voice/README.md", "voice/READ ME.txt")])
    out = BOB / "dist" / "Bob-Setup-No-API-local.exe"
    compile("bob", "BOB", looks.BOB, picture, icon, inside, out)
    print(out)


main()
