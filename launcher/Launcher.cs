// TerminatorPOV.exe: one file that carries the whole app.
// First start unpacks it to %LOCALAPPDATA%\TerminatorPOV, later starts open it straight away.
using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Text;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyTitle("Terminator POV AI")]
[assembly: AssemblyProduct("Terminator POV AI")]
[assembly: AssemblyVersion("2.0.0.0")]
[assembly: AssemblyFileVersion("2.0.0.0")]

// read-only window onto the zip that is appended to this exe
class Slice : Stream {
    readonly Stream s; readonly long start, len; long pos;
    public Slice(Stream s, long start, long len) { this.s = s; this.start = start; this.len = len; }
    public override bool CanRead { get { return true; } }
    public override bool CanSeek { get { return true; } }
    public override bool CanWrite { get { return false; } }
    public override long Length { get { return len; } }
    public override long Position { get { return pos; } set { pos = value; } }
    public override void Flush() { }
    public override int Read(byte[] b, int o, int n) {
        if (pos >= len) return 0;
        s.Position = start + pos;
        int r = s.Read(b, o, (int)Math.Min(n, len - pos)); pos += r; return r;
    }
    public override long Seek(long o, SeekOrigin w) { pos = w == SeekOrigin.Begin ? o : w == SeekOrigin.Current ? pos + o : len + o; return pos; }
    public override void SetLength(long v) { throw new NotSupportedException(); }
    public override void Write(byte[] b, int o, int n) { throw new NotSupportedException(); }
}

class Splash : Form {
    public float Progress = -1; readonly Image img;
    public Splash() {
        img = Image.FromStream(Assembly.GetExecutingAssembly().GetManifestResourceStream("splash.png"));
        FormBorderStyle = FormBorderStyle.None; StartPosition = FormStartPosition.CenterScreen; ShowInTaskbar = false; TopMost = true;
        ClientSize = new Size(img.Width, img.Height); DoubleBuffered = true; Cursor = Cursors.AppStarting;
        var t = new System.Windows.Forms.Timer { Interval = 40 }; t.Tick += delegate { Invalidate(); }; t.Start();
    }
    protected override void OnPaint(PaintEventArgs e) {
        e.Graphics.DrawImage(img, 0, 0, img.Width, img.Height);
        float x = 60, w = img.Width - 120, y = img.Height - 38;
        using (var b = new SolidBrush(Color.FromArgb(39, 43, 53))) e.Graphics.FillRectangle(b, x, y, w, 4);
        using (var b = new SolidBrush(Color.FromArgb(255, 59, 46))) {
            if (Progress >= 0 && Progress < 1) { e.Graphics.FillRectangle(b, x, y, w * Progress, 4); return; }
            float k = (Environment.TickCount & 0x7fffffff) % 1100 / 1100f, a = Math.Max(0, k * 1.3f - 0.3f), z = Math.Min(1, k * 1.3f);
            e.Graphics.FillRectangle(b, x + w * a, y, w * (z - a), 4);
        }
    }
}

static class Program {
    const string Name = "TerminatorPOVApp.exe";
    static Splash splash;

    static string Quote(string a) {
        if (a.Length > 0 && a.IndexOfAny(new[] { ' ', '\t', '"' }) < 0) return a;
        var sb = new StringBuilder("\""); int slashes = 0;
        foreach (char c in a) {
            if (c == '\\') { slashes++; continue; }
            sb.Append('\\', c == '"' ? slashes * 2 + 1 : slashes); slashes = 0; sb.Append(c);
        }
        return sb.Append('\\', slashes * 2).Append('"').ToString();
    }

    static void Unpack(string self, string root, string dir) {
        using (var f = new FileStream(self, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 20)) {
            var tail = new byte[16]; f.Seek(-16, SeekOrigin.End); f.Read(tail, 0, 16);
            if (Encoding.ASCII.GetString(tail, 8, 8) != "TPOVZIP1") throw new InvalidDataException("This download is incomplete. Please download it again.");
            long len = BitConverter.ToInt64(tail, 0), total = 0, done = 0;
            string tmp = dir + ".part";
            if (Directory.Exists(tmp)) Directory.Delete(tmp, true);
            string guard = Path.GetFullPath(tmp) + "\\";
            using (var z = new ZipArchive(new Slice(f, f.Length - 16 - len, len), ZipArchiveMode.Read)) {
                foreach (var e in z.Entries) total += e.Length;
                var buf = new byte[1 << 20];
                foreach (var e in z.Entries) {
                    string p = Path.GetFullPath(Path.Combine(tmp, e.FullName));
                    if (!p.StartsWith(guard, StringComparison.OrdinalIgnoreCase)) throw new InvalidDataException("Bad archive.");
                    if (e.FullName.EndsWith("/")) { Directory.CreateDirectory(p); continue; }
                    Directory.CreateDirectory(Path.GetDirectoryName(p));
                    using (var src = e.Open()) using (var dst = File.Create(p)) {
                        int n; while ((n = src.Read(buf, 0, buf.Length)) > 0) { dst.Write(buf, 0, n); done += n; if (splash != null) splash.Progress = (float)done / total; }
                    }
                }
            }
            for (int i = 0; ; i++) {            // virus scanners may hold a file for a moment
                try { Directory.Move(tmp, dir); break; } catch (IOException) { if (i > 40) throw; Thread.Sleep(150); } catch (UnauthorizedAccessException) { if (i > 40) throw; Thread.Sleep(150); }
            }
            foreach (var old in Directory.GetDirectories(root, "app-*")) {
                if (string.Equals(old, dir, StringComparison.OrdinalIgnoreCase)) continue;
                try { string d = old + ".old"; Directory.Move(old, d); Directory.Delete(d, true); } catch (Exception) { }
            }
        }
    }

    static int Work(string[] args, bool quiet) {
        string self = Assembly.GetExecutingAssembly().Location;
        string root = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "TerminatorPOV");
        string dir = Path.Combine(root, "app-" + BUILD.Id);
        Directory.CreateDirectory(root);
        using (var m = new Mutex(false, "TerminatorPOV.Unpack")) {
            try { m.WaitOne(); } catch (AbandonedMutexException) { }
            try { if (!File.Exists(Path.Combine(dir, Name))) Unpack(self, root, dir); } finally { m.ReleaseMutex(); }
        }
        string ev = "TerminatorPOV.Ready." + Process.GetCurrentProcess().Id;
        using (var ready = new EventWaitHandle(false, EventResetMode.ManualReset, ev)) {
            var si = new ProcessStartInfo(Path.Combine(dir, Name), string.Join(" ", Array.ConvertAll(args, Quote))) { UseShellExecute = false, WorkingDirectory = Environment.CurrentDirectory };
            si.EnvironmentVariables["TPOV_READY"] = ev;
            si.EnvironmentVariables["TPOV_HOME"] = Path.GetDirectoryName(self);
            using (var p = Process.Start(si)) {
                if (quiet) { p.WaitForExit(); return p.ExitCode; }
                for (int i = 0; i < 600 && !p.HasExited && !ready.WaitOne(50); i++) { }
                return 0;
            }
        }
    }

    [STAThread]
    static int Main(string[] args) {
        bool quiet = Array.Exists(args, a => a == "--analyze" || a == "-h" || a == "--help" || a.StartsWith("--analyze="));
        try {
            if (quiet) return Work(args, true);
            Application.EnableVisualStyles();
            splash = new Splash();
            Exception err = null;
            splash.Shown += delegate {
                new Thread(() => {
                    try { Work(args, false); } catch (Exception e) { err = e; }
                    splash.BeginInvoke(new Action(splash.Close));
                }) { IsBackground = true }.Start();
            };
            Application.Run(splash);
            if (err != null) throw err;
            return 0;
        } catch (Exception e) {
            if (quiet) Console.Error.WriteLine("error: " + e.Message);
            else MessageBox.Show(e.Message, "Terminator POV AI", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
