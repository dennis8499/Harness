using System.Threading;

namespace VerifyCodeLogic;

public static class CSharpTrace
{
    private sealed record Frame(string Function, Frame? Parent);

    private sealed class Recording
    {
        public readonly List<string> Events = [];
        public Frame? Top;
        public bool Invalid;

        public void Add(string entry)
        {
            if (Events.Count == 8192)
                Invalid = true;
            else
                Events.Add(entry);
        }
    }

    private static readonly AsyncLocal<Recording?> Active = new();
    private static readonly AsyncLocal<Frame?> Current = new();

    public static void Start()
    {
        Current.Value = null;
        Active.Value = new Recording();
    }

    public static string[] Stop()
    {
        var recording = Active.Value;
        Active.Value = null;
        Current.Value = null;
        if (recording == null)
            return [];
        lock (recording)
            return recording.Invalid || recording.Top != null ? [] : recording.Events.ToArray();
    }

    public static void Enter(string function)
    {
        if (Active.Value is not { } recording)
            return;
        lock (recording)
        {
            if (!ReferenceEquals(recording.Top, Current.Value))
                recording.Invalid = true;
            var frame = new Frame(function, Current.Value);
            Current.Value = recording.Top = frame;
            recording.Add(">" + function);
        }
    }

    public static void Leave(string function)
    {
        if (Active.Value is not { } recording)
            return;
        lock (recording)
        {
            if (Current.Value is not { } frame || frame.Function != function || !ReferenceEquals(recording.Top, frame))
            {
                recording.Invalid = true;
                return;
            }
            Current.Value = recording.Top = frame.Parent;
            recording.Add("<" + function);
        }
    }

    public static void Hit(string edge)
    {
        if (Active.Value is not { } recording)
            return;
        lock (recording)
        {
            if (Current.Value == null || !ReferenceEquals(recording.Top, Current.Value))
                recording.Invalid = true;
            else
                recording.Add(edge);
        }
    }

    public static bool Test(string edge, bool value)
    {
        Hit(edge + (value ? ".1" : ".0"));
        return value;
    }
}
