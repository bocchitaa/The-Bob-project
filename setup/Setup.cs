// The setup of Bob and of Smooth Bocchita Edition: one window, no terminal, no administrator rights.
// build.py compiles it with the C# compiler that is part of Windows. The look is in looks.py.
//   /define:BOB        Bob Setup.exe            /define:BOB;BYE   Uninstall Bob.exe
//   /define:SMOOTH     Smooth Bocchita Edition Setup.exe (Smooth has an uninstaller of its own)
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Net.Sockets;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Runtime.Versioning;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Interop;
using System.Windows.Markup;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using Microsoft.Win32;

[assembly: TargetFramework(".NETFramework,Version=v4.7.2")]
[assembly: AssemblyVersion("1.0.0.0")]
[assembly: AssemblyCopyright("(C) 2026 bocchita. GPL-3.0")]
#if BOB
[assembly: AssemblyTitle("Bob")]
[assembly: AssemblyProduct("Bob")]
#else
[assembly: AssemblyTitle("Smooth Bocchita Edition")]
[assembly: AssemblyProduct("Smooth Bocchita Edition")]
#endif

class Stopped : Exception { }

/// Where things go. With --test everything stays in one folder, and in one key of the registry.
static class Place
{
    public static string Test;
    static string Folder(Environment.SpecialFolder real, string name)
    {
        if (Test == null) return Environment.GetFolderPath(real);
        return Directory.CreateDirectory(Path.Combine(Test, name)).FullName;
    }
    public static string Local { get { return Folder(Environment.SpecialFolder.LocalApplicationData, "Local"); } }
    public static string Desktop { get { return Folder(Environment.SpecialFolder.DesktopDirectory, "Desktop"); } }
    public static string Menu { get { return Folder(Environment.SpecialFolder.Programs, "Menu"); } }
    const string Windows = @"Microsoft\Windows\CurrentVersion\";
    static string Root { get { return Test == null ? @"Software\" : @"Software\BocchitaSetupTest\"; } }
    public static RegistryKey Key(string name) { return Registry.CurrentUser.CreateSubKey(Root + Windows + name); }
    public static void DeleteKey(string name) { Registry.CurrentUser.DeleteSubKeyTree(Root + Windows + name, false); }
    public static string Read(string key, string name)
    {
        using (var k = Registry.CurrentUser.OpenSubKey(Root + Windows + key)) return k == null ? "" : (k.GetValue(name) as string ?? "");
    }
    public static bool Inside(string path, string folder)
    {
        return (path + "\\").StartsWith(folder.TrimEnd('\\') + "\\", StringComparison.OrdinalIgnoreCase);
    }
}

/// The work itself, without a window. `Tell` gets how much is done, in percent, and `Stop` ends it early.
class Work
{
    public Action<int, string> Tell = delegate { };
    public volatile bool Stop;
    readonly string folder;
    public Work(string folder) { this.folder = Path.GetFullPath(folder); }

    static Stream Resource(string name) { return Assembly.GetExecutingAssembly().GetManifestResourceStream(name); }

    static void Run(string program, string words, int seconds)
    {
        using (var p = Process.Start(new ProcessStartInfo(program, words) { UseShellExecute = false }))
            if (p.WaitForExit(seconds * 1000) && p.ExitCode != 0)
                throw new Exception(Path.GetFileName(program) + " " + words + " did not work.");
    }

    static void Shortcut(string link, string target, string about)
    {
        dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        dynamic s = shell.CreateShortcut(link);
        s.TargetPath = target;
        s.WorkingDirectory = Path.GetDirectoryName(target);
        s.Description = about;
        s.Save();
    }

    static void Autostart(string name, string command, bool on)
    {
        using (var k = Place.Key("Run"))
            if (on) k.SetValue(name, command);
            else k.DeleteValue(name, false);
        // The switch of the Task Manager for it
        using (var k = Place.Key(@"Explorer\StartupApproved\Run")) k.DeleteValue(name, false);
    }

    /// Unpacks everything into `to`. If it is stopped or fails in a new folder, it takes its files away again.
    List<string> Unpack(string to, int from, int until, string word)
    {
        var made = new List<string>();
        bool fresh = !Directory.Exists(to) || !Directory.EnumerateFileSystemEntries(to).Any();
        try
        {
            using (var zip = new ZipArchive(Resource("payload.zip")))
            {
                long all = zip.Entries.Sum(e => e.Length), done = 0;
                foreach (var e in zip.Entries.Where(e => !e.FullName.EndsWith("/")))
                {
                    if (Stop) throw new Stopped();
                    string file = Path.GetFullPath(Path.Combine(to, e.FullName));
                    if (!Place.Inside(file, to)) throw new Exception("A damaged setup file.");
                    Directory.CreateDirectory(Path.GetDirectoryName(file));
                    made.Add(file);
                    for (int n = 0; ; n++)
                        try { e.ExtractToFile(file, true); break; }
                        catch (IOException) { if (n == 20) throw; Thread.Sleep(250); } // the old one may still be closing
                    done += e.Length;
                    Tell(from + (int)(done * (until - from) / Math.Max(1, all)), word);
                }
            }
        }
        catch
        {
            if (fresh) Delete(made, to);
            throw;
        }
        return made;
    }

    /// Only these files, and then the folders they leave empty.
    static void Delete(IEnumerable<string> files, string top)
    {
        var folders = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach (string f in files)
        {
            if (!Place.Inside(f, top)) continue;
            for (int n = 0; File.Exists(f); n++)
                try { File.SetAttributes(f, FileAttributes.Normal); File.Delete(f); }
                catch (Exception) { if (n == 20) throw; Thread.Sleep(250); } // it may still be closing
            for (string d = Path.GetDirectoryName(f); d != null && Place.Inside(d, top); d = Path.GetDirectoryName(d)) folders.Add(d);
        }
        foreach (string d in folders.OrderByDescending(d => d.Length))
            if (Directory.Exists(d) && !Directory.EnumerateFileSystemEntries(d).Any()) Directory.Delete(d);
    }

#if BOB
    const string List = "installed.txt";
    const string Entry = @"Uninstall\Bob";
    string Exe { get { return Path.Combine(folder, "BOB.exe"); } }
    static string Note { get { return Path.Combine(Place.Local, "BOB", "where.txt"); } }

    /// Asks Bob to leave, wherever he runs from. What is still in this folder after that is ended.
    void Close()
    {
        if (Place.Test == null)
            try
            {
                using (var c = new TcpClient())
                {
                    c.Connect("127.0.0.1", 47622);
                    c.GetStream().Write(Encoding.ASCII.GetBytes("bye\n"), 0, 4);
                    Thread.Sleep(300);
                }
            }
            catch (SocketException) { } // he is not there
            catch (IOException) { }
        for (int n = 0; n < 32; n++)
        {
            var ours = Process.GetProcessesByName("BOB").Where(p =>
            {
                try { return Place.Inside(p.MainModule.FileName, folder); } catch (Exception) { return false; }
            }).ToList();
            if (ours.Count == 0) return;
            if (n > 24) foreach (var p in ours) try { p.Kill(); } catch (Exception) { }
            Thread.Sleep(250);
        }
        throw new Exception("Bob is still running. Close him and try again.");
    }

    /// The data folder of the Bob that was used until now, or null.
    string EarlierData()
    {
        var places = new List<string>();
        try
        {
            string exe = Path.GetDirectoryName(File.ReadAllText(Note).Trim().Trim('"').Split('"')[0]);
            places.Add(Path.Combine(exe, "data"));
            if (exe.EndsWith(@"\dist\BOB", StringComparison.OrdinalIgnoreCase)) places.Add(Path.Combine(exe, @"..\..\data"));
        }
        catch (Exception) { } // no note, so no Bob before this one
        places.Add(Path.Combine(Place.Local, "BOB"));
        return places.Select(Path.GetFullPath).FirstOrDefault(p => File.Exists(Path.Combine(p, "settings.json")) && !Place.Inside(p, folder));
    }

    void BringAlong(string from, string to)
    {
        string[] files = { "tasks.json", "notes.txt", "history.json", "greeted.txt" };
        string[] folders = { "models", "voice_replies", "player_profile", "player_profile_edge" };
        var all = files.Select(f => Path.Combine(from, f)).Where(File.Exists).ToList();
        foreach (string d in folders.Select(d => Path.Combine(from, d)).Where(Directory.Exists))
            all.AddRange(Directory.EnumerateFiles(d, "*", SearchOption.AllDirectories));
        all.Add(Path.Combine(from, "settings.json")); // last: with it he counts as moved
        for (int n = 0; n < all.Count; n++)
        {
            if (Stop) throw new Stopped();
            string there = Path.Combine(to, all[n].Substring(from.Length).TrimStart('\\'));
            Directory.CreateDirectory(Path.GetDirectoryName(there));
            File.Copy(all[n], there, true);
            Tell(60 + 34 * n / all.Count, "Bringing your settings and voices");
        }
    }

    public static string UsualFolder()
    {
        string before = Place.Read(Entry, "InstallLocation");
        return before != "" ? before : Path.Combine(Place.Local, @"Programs\Bob");
    }
    public static bool StartsWithWindows() { return Place.Read("Run", "BOB") != ""; }

    public void Install(bool autostart)
    {
        if (File.Exists(Path.Combine(folder, "start_bob.pyw"))) throw new Exception("That folder holds the code of Bob. Please choose another one.");
        Tell(1, "Closing the old Bob");
        Close();
        string list = Path.Combine(folder, List);
        if (File.Exists(list)) Delete(File.ReadAllLines(list).Select(f => Path.Combine(folder, f)), folder); // the version before
        var made = Unpack(folder, 3, 60, "Unpacking his things");
        File.WriteAllLines(list, made.Select(f => f.Substring(folder.TrimEnd('\\').Length + 1)));
        string data = Path.Combine(folder, "data"), earlier = EarlierData();
        try { if (earlier != null && !File.Exists(Path.Combine(data, "settings.json"))) BringAlong(earlier, data); }
        catch (Stopped) { Directory.CreateDirectory(data); Delete(made.Concat(Directory.EnumerateFiles(data, "*", SearchOption.AllDirectories)).Concat(new[] { list }), folder); throw; }
        Tell(95, "Adding him to Start");
        Shortcut(Path.Combine(Place.Menu, "Bob.lnk"), Exe, "Bob, the voice assistant");
        string onDesktop = Path.Combine(Place.Desktop, "BOB.lnk");
        if (File.Exists(onDesktop)) Shortcut(onDesktop, Exe, "Bob, the voice assistant");
        Autostart("BOB", "\"" + Exe + "\" --quiet", autostart);
        Directory.CreateDirectory(Path.GetDirectoryName(Note));
        File.WriteAllText(Note, "\"" + Exe + "\""); // so Smooth finds him
        using (var k = Place.Key(Entry))
        {
            k.SetValue("DisplayName", "Bob");
            k.SetValue("DisplayVersion", "1.0");
            k.SetValue("Publisher", "bocchita");
            k.SetValue("DisplayIcon", Exe);
            k.SetValue("InstallLocation", folder);
            k.SetValue("UninstallString", "\"" + Path.Combine(folder, "Uninstall Bob.exe") + "\"");
            k.SetValue("EstimatedSize", (int)(made.Sum(f => new FileInfo(f).Length) / 1024), RegistryValueKind.DWord);
            k.SetValue("NoModify", 1, RegistryValueKind.DWord);
            k.SetValue("NoRepair", 1, RegistryValueKind.DWord);
        }
        Tell(100, "");
    }
    public void Start() { Process.Start(new ProcessStartInfo(Exe) { WorkingDirectory = folder }); }

    // The Fish Audio key and the voice, kept as Bob keeps them: the key is locked to this Windows account (secret.py).
    string Settings { get { return Path.Combine(folder, "data", "settings.json"); } }
    Dictionary<string, object> Values()
    {
        try { return new JavaScriptSerializer().Deserialize<Dictionary<string, object>>(File.ReadAllText(Settings)) ?? new Dictionary<string, object>(); }
        catch (IOException) { return new Dictionary<string, object>(); }
        catch (ArgumentException) { return new Dictionary<string, object>(); }
    }
    static bool Has(Dictionary<string, object> v, string name) { return v.ContainsKey(name) && !string.IsNullOrEmpty(v[name] as string); }
    public bool NeedsKeys() { var v = Values(); return !Has(v, "fish_key") && !Shared() || !Has(v, "voice_id"); }
    /// Bob also takes the key of Long Voice (settings.py). Only whether there is one matters here.
    static bool Shared()
    {
        try { return Has(new JavaScriptSerializer().Deserialize<Dictionary<string, object>>(File.ReadAllText(Path.Combine(Place.Local, "LongVoice", "settings.json"))), "key"); }
        catch (Exception) { return false; }
    }
    public void KeepKeys(string key, string voice)
    {
        var v = Values();
        if (v.Count == 0) v["set_up"] = false; // a new Bob: his window shows the rest at the first start
        if (key != "") v["fish_key"] = "encrypted:" + Convert.ToBase64String(ProtectedData.Protect(Encoding.UTF8.GetBytes(key), null, DataProtectionScope.CurrentUser));
        if (voice != "") v["voice_id"] = voice;
        Directory.CreateDirectory(Path.GetDirectoryName(Settings));
        string temp = Settings + ".new";
        File.WriteAllText(temp, new JavaScriptSerializer().Serialize(v));
        if (File.Exists(Settings)) File.Replace(temp, Settings, null); else File.Move(temp, Settings);
    }

    /// Everything Install made. His data only if you say so, and only what Bob himself keeps there.
    public void Remove(bool keepData)
    {
        string list = Path.Combine(folder, List);
        if (!File.Exists(list)) throw new Exception("Bob is not installed in this folder.");
        Tell(5, "Saying goodbye to Smooth");
        Close();
        Tell(25, "Packing his things");
        foreach (string link in new[] { Path.Combine(Place.Menu, "Bob.lnk"), Path.Combine(Place.Desktop, "BOB.lnk") })
        {
            if (!File.Exists(link)) continue;
            dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
            if (Place.Inside((string)shell.CreateShortcut(link).TargetPath, folder)) File.Delete(link);
        }
        if (Place.Read("Run", "BOB").IndexOf("\"" + Exe + "\"", StringComparison.OrdinalIgnoreCase) >= 0) Autostart("BOB", "", false);
        if (string.Equals(Place.Read(Entry, "InstallLocation"), folder, StringComparison.OrdinalIgnoreCase)) Place.DeleteKey(Entry);
        if (File.Exists(Note) && File.ReadAllText(Note).IndexOf(Exe, StringComparison.OrdinalIgnoreCase) >= 0) Delete(new[] { Note }, Path.GetDirectoryName(Note));
        Tell(45, "Packing his things");
        string data = Path.Combine(folder, "data");
        if (!keepData && Directory.Exists(data))
        {
            string[] files = { "settings.json", "settings.tmp", "bob.log", "last_recording.wav", "tasks.json", "tasks.tmp", "lens.html", "apps.json",
                               "notes.txt", "prayer.html", "history.json", "greeted.txt" };
            string[] folders = { "models", "voice_replies", "player_profile", "player_profile_edge" };
            foreach (string d in folders.Select(d => Path.Combine(data, d)).Where(Directory.Exists)) Directory.Delete(d, true);
            Delete(files.Select(f => Path.Combine(data, f)), data);
        }
        Tell(70, "Cleaning his kitchen");
        Delete(File.ReadAllLines(list).Select(f => Path.Combine(folder, f)).Concat(new[] { list }), folder);
        if (Directory.Exists(data) && !Directory.EnumerateFileSystemEntries(data).Any()) Directory.Delete(data);
        if (Directory.Exists(folder) && !Directory.EnumerateFileSystemEntries(folder).Any()) Directory.Delete(folder);
        Tell(100, "");
    }
#else
    const string Name = "SmoothBocchitaEdition.exe";
    string App { get { return Path.Combine(folder, "App"); } }

    public static string UsualFolder()
    {
        string before = Place.Read(@"Uninstall\Smooth", "InstallLocation");
        if (Path.GetFileName(before.TrimEnd('\\')).Equals("App", StringComparison.OrdinalIgnoreCase)) return Path.GetDirectoryName(before.TrimEnd('\\'));
        return Path.Combine(Place.Local, @"Programs\Smooth Bocchita Edition");
    }
    public static bool StartsWithWindows() { return Place.Read(@"Uninstall\Smooth", "InstallLocation") == "" || Place.Read("Run", "Smooth") != ""; }

    public void Install(bool autostart)
    {
        Tell(2, "Closing the old Smooth");
        if (Place.Test == null) Quit();
        Unpack(App, 10, 60, "Copying Smooth");
        Tell(70, "Keeping your settings");
        string settings = Path.Combine(Place.Local, "Smooth");
        string first = Path.Combine(App, "config.toml");
        if (!File.Exists(Path.Combine(settings, "config.toml")))
        {
            Directory.CreateDirectory(settings);
            File.Copy(first, Path.Combine(settings, "config.toml"));
        }
        File.Delete(first);
        Tell(85, "Adding it to the Start menu");
        string exe = Path.Combine(App, Name);
        if (Place.Test == null) Run(exe, "--install", 60); // the Start menu and Installed apps, with an uninstaller
        Autostart("Smooth", "\"" + exe + "\"", autostart);
        Tell(100, "");
    }

    /// The new program asks the running one to leave, which gives the taskbar back first.
    static void Quit()
    {
        string file = Path.Combine(Path.GetTempPath(), "smooth-" + Guid.NewGuid().ToString("N") + ".exe");
        try
        {
            using (var zip = new ZipArchive(Resource("payload.zip"))) zip.GetEntry(Name).ExtractToFile(file);
            Run(file, "--quit", 20);
        }
        finally { File.Delete(file); }
    }
    public void Start() { Process.Start(new ProcessStartInfo(Path.Combine(App, Name)) { WorkingDirectory = App }); }
#endif
}

/// The folder window of Windows.
static class Choose
{
    [ComImport, Guid("DC1C5A9C-E88A-4dde-A5A1-60F82A20AEF7")] class Dialog { }
    [ComImport, Guid("42f85136-db7e-439c-85f1-e4075d135fc8"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IDialog
    {
        [PreserveSig] int Show(IntPtr owner);
        void SetFileTypes(); void SetFileTypeIndex(); void GetFileTypeIndex(); void Advise(); void Unadvise();
        void SetOptions(uint o);
        void GetOptions(out uint o);
        void SetDefaultFolder(); void SetFolder(); void GetFolder(); void GetCurrentSelection(); void SetFileName(); void GetFileName();
        void SetTitle([MarshalAs(UnmanagedType.LPWStr)] string t);
        void SetOkButtonLabel(); void SetFileNameLabel();
        void GetResult(out IItem item);
    }
    [ComImport, Guid("43826D1E-E718-42EE-BC55-A1E261C37BFE"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IItem
    {
        void BindToHandler(); void GetParent();
        void GetDisplayName(uint kind, [MarshalAs(UnmanagedType.LPWStr)] out string name);
    }
    public static string Folder(Window owner, string title)
    {
        var d = (IDialog)new Dialog();
        uint o;
        d.GetOptions(out o);
        d.SetOptions(o | 0x20 | 0x40); // folders, on a disk
        d.SetTitle(title);
        if (d.Show(new WindowInteropHelper(owner).Handle) != 0) return null;
        IItem item;
        string path;
        d.GetResult(out item);
        item.GetDisplayName(0x80058000, out path);
        return path;
    }
}

class Page : Window
{
    readonly FrameworkElement root;
    readonly bool moves = SystemParameters.ClientAreaAnimation;
    readonly DispatcherTimer timer = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(16) };
    string state = "ready";
    volatile int real;
    volatile string word = "";
    double shown;
    Work work;

    T Get<T>(string name) where T : class { return root.FindName(name) as T; }

    static ImageSource Picture(string name)
    {
        var b = new BitmapImage();
        b.BeginInit();
        b.StreamSource = Assembly.GetExecutingAssembly().GetManifestResourceStream(name);
        b.CacheOption = BitmapCacheOption.OnLoad;
        b.EndInit();
        return b;
    }

    public Page(string folder)
    {
        using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("page.xaml")) root = (FrameworkElement)XamlReader.Load(s);
        Content = root;
        NameScope.SetNameScope(this, NameScope.GetNameScope(root));
#if BYE
        Title = "Remove Bob";
#elif BOB
        Title = "Bob Setup";
#else
        Title = "Smooth Bocchita Edition Setup";
#endif
        foreach (string name in new[] { "Picture", "Line", "Real" })
            if (Get<Image>(name) != null) Get<Image>(name).Source = Picture(name.ToLower() + ".png");
        WindowStyle = WindowStyle.None;
        AllowsTransparency = true;
        Background = Brushes.Transparent;
        ResizeMode = ResizeMode.CanMinimize;
        Width = root.Width; Height = root.Height; // known before it opens, so it really opens in the middle
        WindowStartupLocation = WindowStartupLocation.CenterScreen;
        UseLayoutRounding = true;

        On("Install", Begin); On("Again", Begin);
        On("Min", delegate { WindowState = WindowState.Minimized; }); On("Back", delegate { Show("ready"); });
        On("Cancel", delegate { work.Stop = true; Get<Button>("Cancel").IsEnabled = false; });
        On("X", Leave); On("Close", Leave); On("Bye", Leave);
        On("Start", Open);
#if BOB && !BYE
        On("Fish", delegate { Process.Start("https://fish.audio"); }); On("Voices", delegate { Process.Start("https://fish.audio/discovery"); });
        On("Later", delegate { Show("done"); });
        On("Save", delegate
        {
            string key = Get<PasswordBox>("Key").Password.Trim(), voice = Get<TextBox>("Voice").Text.Trim();
            // The address of the voice's page is fine too
            var id = System.Text.RegularExpressions.Regex.Match(voice, "[0-9a-fA-F]{32}");
            if (key == "" || !id.Success) { Get<TextBlock>("Odd").Text = key == "" ? "The API key is still missing." : "A voice ID has 32 letters and numbers. It is in the address of the voice's page."; return; }
            try { work.KeepKeys(key, id.Value); } catch (Exception e) { Get<TextBlock>("Odd").Text = e.Message; return; }
            Get<PasswordBox>("Key").Clear();
            Show("done");
        });
#endif
        if (Get<TextBlock>("Path") != null)
        {
            Get<TextBlock>("Path").Text = folder;
            Get<TextBlock>("Path").ToolTip = folder;
            Get<CheckBox>("Auto").IsChecked = Work.StartsWithWindows();
            On("Change", delegate
            {
                string f = Choose.Folder(this, "Choose a folder");
                if (f == null) return;
#if BOB
                string own = "Bob";
#else
                string own = "Smooth Bocchita Edition";
#endif
                // Always a folder of its own
                f = Path.GetFileName(f).Equals(own, StringComparison.OrdinalIgnoreCase) ? f : Path.Combine(f, own);
                Get<TextBlock>("Path").Text = f;
                Get<TextBlock>("Path").ToolTip = f;
            });
        }
        this.folder = folder;
        root.MouseLeftButtonDown += delegate(object o, MouseButtonEventArgs e) { if (e.ButtonState == MouseButtonState.Pressed) DragMove(); };
        KeyDown += delegate(object o, KeyEventArgs e) { if (e.Key == Key.Escape) Leave(); };
        Closing += delegate(object o, System.ComponentModel.CancelEventArgs e) { e.Cancel = state == "work"; };
        timer.Tick += delegate { Grow(); };
        Show("ready");
    }
    readonly string folder;

    void On(string name, Action act)
    {
        var b = Get<Button>(name);
        if (b != null) b.Click += delegate { act(); };
    }
    void Leave() { if (state != "work") Close(); }

    /// Every part says in its Tag in which states it is there, as in Tag="ready opts".
    public void Show(string s)
    {
        state = s;
        Visit(root);
        double all = s == "done" || s == "keys" ? 100 : 0;
        if (s != "work") { shown = all; Draw(); }
        Move();
    }
    void Visit(DependencyObject o)
    {
        var e = o as FrameworkElement;
        if (e != null && e.Tag is string) e.Visibility = ((string)e.Tag).Split(' ').Contains(state) ? Visibility.Visible : Visibility.Collapsed;
        foreach (object c in LogicalTreeHelper.GetChildren(o)) if (c is DependencyObject) Visit((DependencyObject)c);
    }

    void Begin()
    {
        string where = folder;
        var path = Get<TextBlock>("Path");
        if (path != null) where = path.Text.Trim();
        if (!Path.IsPathRooted(where)) { Fail(new Exception("Please choose a folder with its full name, such as D:\\Apps.")); return; }
        try { work = new Work(where); } catch (Exception e) { Fail(e); return; }
        bool keep = Get<CheckBox>("Desk") != null && Get<CheckBox>("Desk").IsChecked == true;
        bool auto = Get<CheckBox>("Auto") != null && Get<CheckBox>("Auto").IsChecked == true;
        var cancel = Get<Button>("Cancel");
        real = 0; shown = 0; word = "";
        Show("work");
        if (cancel != null)
        {
            // Half an update cannot be undone, so then there is nothing to cancel.
            cancel.IsEnabled = true;
            if (Directory.Exists(where) && Directory.EnumerateFileSystemEntries(where).Any()) cancel.Visibility = Visibility.Collapsed;
        }
        work.Tell = delegate(int n, string w) { real = n; if (w != "") word = w; };
        timer.Start();
        var t = new Thread(delegate()
        {
            Exception wrong = null;
            try
            {
#if BYE
                work.Remove(keep);
#else
                work.Install(auto);
#endif
            }
            catch (Exception e) { wrong = e; }
            if (wrong != null) Dispatcher.BeginInvoke((Action)delegate { timer.Stop(); if (wrong is Stopped) Show("ready"); else Fail(wrong); });
        });
        t.SetApartmentState(ApartmentState.STA); // for the shortcuts
        t.IsBackground = false;
        t.Start();
    }
    void Fail(Exception e)
    {
        Get<TextBlock>("Wrong").Text = e.Message;
        Show("fail");
    }

    /// What is shown runs after what is done, so the picture does not jump.
    void Grow()
    {
        if (shown < real) shown = Math.Min(real, shown + (moves ? 0.75 : 100));
        Draw();
        if (shown < 100) return;
        timer.Stop();
#if BOB && !BYE
        Show(work.NeedsKeys() ? "keys" : "done");
#else
        Show("done");
#endif
    }

#if BOB
    void Draw()
    {
        Get<FrameworkElement>("Rail").Width = 940 * shown / 100;
        if (word != "") Get<TextBlock>("Step").Text = word;
#if BYE
        Write(state == "ready" ? "BOB" : state == "work" ? (int)shown + "%" : state == "done" ? "Bye" : "Sorry,\nsir");
#else
        Write(state == "ready" ? "BOB" : state == "work" ? (int)shown + "%" : state == "keys" ? "My voice,\nplease" : state == "done" ? "Ready,\nsir" : "Sorry,\nsir");
#endif
    }
    /// On his sign. New words flip in, a number only counts.
    void Write(string text)
    {
        var sign = Get<TextBlock>("Sign");
        if (sign.Text == text) return;
        bool counts = sign.Text.EndsWith("%") && text.EndsWith("%");
        sign.Text = text;
        sign.FontSize = text.Length > 6 ? 27 : 36;
        if (counts || !moves || !IsVisible) return;
        sign.RenderTransform.BeginAnimation(ScaleTransform.ScaleYProperty, new DoubleAnimation(0.1, 1, new Duration(TimeSpan.FromSeconds(0.34))) { EasingFunction = new BackEase { Amplitude = 0.4 } });
    }
    void Move()
    {
        var up = Get<TranslateTransform>("Up"); var lean = Get<RotateTransform>("Lean");
        up.BeginAnimation(TranslateTransform.YProperty, null);
        lean.BeginAnimation(RotateTransform.AngleProperty, null);
        if (!moves) return;
        if (state == "work")
        {
            var there = new Duration(TimeSpan.FromSeconds(1.1));
            up.BeginAnimation(TranslateTransform.YProperty, new DoubleAnimation(3, -3, there) { AutoReverse = true, RepeatBehavior = RepeatBehavior.Forever, EasingFunction = new SineEase { EasingMode = EasingMode.EaseInOut } });
            lean.BeginAnimation(RotateTransform.AngleProperty, new DoubleAnimation(-0.5, 0.5, there) { AutoReverse = true, RepeatBehavior = RepeatBehavior.Forever });
        }
        if (state == "done")
        {
            var hop = new DoubleAnimationUsingKeyFrames();
            hop.KeyFrames.Add(new EasingDoubleKeyFrame(0, KeyTime.FromTimeSpan(TimeSpan.Zero)));
            hop.KeyFrames.Add(new EasingDoubleKeyFrame(-22, KeyTime.FromTimeSpan(TimeSpan.FromSeconds(0.28)), new QuadraticEase { EasingMode = EasingMode.EaseOut }));
            hop.KeyFrames.Add(new EasingDoubleKeyFrame(0, KeyTime.FromTimeSpan(TimeSpan.FromSeconds(0.75)), new BounceEase { Bounces = 1, Bounciness = 4 }));
            up.BeginAnimation(TranslateTransform.YProperty, hop);
        }
    }
#else
    /// Left of the line it is the real bar, right of it the drawing.
    void Draw()
    {
        double x = 940 * shown / 100;
        Get<Image>("Real").Clip = new RectangleGeometry(new Rect(0, 0, x, 560));
        Get<Image>("Line").Clip = new RectangleGeometry(new Rect(x, 0, 940 - x, 560));
        Canvas.SetLeft(Get<FrameworkElement>("Rim"), x);
        Get<TextBlock>("Num").Text = (int)shown + "%";
        if (word != "") Get<TextBlock>("Step").Text = word;
    }
    bool drawn;
    /// The first time, the drawing draws itself.
    void Move()
    {
        if (drawn || !moves) return;
        drawn = true;
        var clip = new RectangleGeometry(new Rect(0, 0, 940, 560));
        Get<Image>("Line").Clip = clip;
        clip.BeginAnimation(RectangleGeometry.RectProperty, new RectAnimation(new Rect(340, 0, 0, 560), new Rect(0, 0, 940, 560), new Duration(TimeSpan.FromSeconds(1.5))) { EasingFunction = new CubicEase() });
    }
#endif

    void Open()
    {
        try { work.Start(); } catch (Exception e) { Fail(e); return; }
#if !BOB
        if (moves)
        {
            // The bar leaves this window downwards, to where the real one is.
            var down = new DoubleAnimation(0, 130, new Duration(TimeSpan.FromSeconds(0.6))) { EasingFunction = new CubicEase { EasingMode = EasingMode.EaseIn } };
            down.Completed += delegate { Close(); };
            Get<FrameworkElement>("Stage").RenderTransform.BeginAnimation(TranslateTransform.YProperty, down);
            Get<FrameworkElement>("Stage").BeginAnimation(OpacityProperty, new DoubleAnimation(1, 0, new Duration(TimeSpan.FromSeconds(0.6))));
            return;
        }
#endif
        Close();
    }

    /// For looking at it without a window: draws one state into a file.
    public void Save(string s, int percent, string file)
    {
        Content = null;
        real = percent;
        Show(s);
        if (s == "work") { shown = percent; word = "Unpacking his things"; Draw(); }
        root.Measure(new Size(double.PositiveInfinity, double.PositiveInfinity));
        root.Arrange(new Rect(root.DesiredSize));
        root.UpdateLayout();
        var b = new RenderTargetBitmap((int)root.ActualWidth, (int)root.ActualHeight, 96, 96, PixelFormats.Pbgra32);
        b.Render(root);
        var p = new PngBitmapEncoder();
        p.Frames.Add(BitmapFrame.Create(b));
        using (var f = File.Create(file)) p.Save(f);
    }
}

static class Program
{
    static string After(List<string> a, string word, string without)
    {
        int n = a.IndexOf(word);
        return n >= 0 && n + 1 < a.Count ? a[n + 1] : without;
    }

    // --test <folder>    keeps shortcuts, settings and registry entries away from the real ones
    // --folder <folder>  where to install; --silent does it without a window, --autostart, --remove-data
    // --picture <state> <percent> <file>
    [STAThread]
    static int Main(string[] words)
    {
        var a = words.ToList();
        Place.Test = After(a, "--test", null);
        string folder = After(a, "--folder", null);
#if BYE
        string here = Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location);
        if (folder == null && !a.Contains("--picture"))
        {
            // A program cannot delete itself: a copy outside the folder does the work.
            string copy = Path.Combine(Path.GetTempPath(), "Remove Bob " + Guid.NewGuid().ToString("N").Substring(0, 8) + ".exe");
            File.Copy(Assembly.GetExecutingAssembly().Location, copy);
            Process.Start(new ProcessStartInfo(copy, string.Join(" ", words.Select(w => "\"" + w + "\"")) + " --folder \"" + here + "\"") { UseShellExecute = false, WorkingDirectory = Path.GetTempPath() });
            return 0;
        }
        try
        {
#endif
        if (folder == null) folder = Work.UsualFolder();
        if (a.Contains("--silent"))
        {
            try
            {
                var w = new Work(folder);
#if BYE
                w.Remove(!a.Contains("--remove-data"));
#else
                w.Install(a.Contains("--autostart"));
#endif
                return 0;
            }
            catch (Exception e) { File.WriteAllText(Path.Combine(Path.GetTempPath(), "bocchita-setup-error.txt"), e.ToString()); return 1; }
        }
        var page = new Page(folder);
        int p = a.IndexOf("--picture");
        if (p >= 0) { page.Save(a[p + 1], int.Parse(a[p + 2]), a[p + 3]); return 0; }
        new Application().Run(page);
        return 0;
#if BYE
        }
        finally
        {
            if (folder != null && !a.Contains("--picture"))
                Process.Start(new ProcessStartInfo("cmd.exe", "/C ping -n 4 127.0.0.1 >nul & del /q \"" + Assembly.GetExecutingAssembly().Location + "\"") { CreateNoWindow = true, UseShellExecute = false, WorkingDirectory = Path.GetTempPath() });
        }
#endif
    }
}
