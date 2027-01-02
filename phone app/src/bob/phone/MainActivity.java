package bob.phone;

import android.app.*;
import android.content.*;
import android.content.res.ColorStateList;
import android.graphics.Typeface;
import android.graphics.drawable.*;
import android.os.*;
import android.speech.RecognizerIntent;
import android.text.*;
import android.view.*;
import android.view.inputmethod.*;
import android.widget.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.text.SimpleDateFormat;
import java.util.*;
import java.util.concurrent.*;
import org.json.*;

/** Bob's window from the PC, made for a phone: talk, tasks, lists and settings. */
public class MainActivity extends Activity {
    private static final String[] PAGES = {"Talk", "Tasks", "Lists", "Settings"};
    private static final int[] ICONS = {R.drawable.talk, R.drawable.tasks, R.drawable.lists, R.drawable.settings};
    private static final int SPEECH = 1, SCAN = 2;

    /** One thing after the other, so that an answer always belongs to its question. */
    private final ExecutorService line = Executors.newSingleThreadExecutor();
    private final Handler ui = new Handler(Looper.getMainLooper());
    private SharedPreferences kept;
    private Link link;
    private byte[] secret;
    private String host;

    private LinearLayout root, tabs, chat, chips, page;
    private FrameLayout room;
    private ScrollView chatScroll;
    private Stage stage;
    private EditText box;
    private TextView status;
    private int shown = -1, waiting, wanted; // wanted: without the look every few seconds
    private boolean visible, asks, shutting;
    private String state = "", problem = "", shownChat = "";
    private JSONArray said = new JSONArray();

    interface Answer {
        void got(JSONObject o) throws JSONException;
    }

    @Override
    public void onCreate(Bundle old) {
        super.onCreate(old);
        kept = getSharedPreferences("bob", MODE_PRIVATE);
        host = kept.getString("host", "");
        try {
            said = new JSONArray(kept.getString("chat", "[]"));
        } catch (JSONException e) {
            // Starts empty
        }
        root = column();
        root.setBackgroundColor(getColor(R.color.page));
        if (Build.VERSION.SDK_INT >= 30) getWindow().setDecorFitsSystemWindows(false);
        root.setOnApplyWindowInsetsListener((v, in) -> {
            int top, bottom, left, right;
            boolean typing;
            if (Build.VERSION.SDK_INT >= 30) {
                android.graphics.Insets bars = in.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                top = bars.top;
                bottom = bars.bottom;
                left = bars.left;
                right = bars.right;
                typing = in.isVisible(WindowInsets.Type.ime());
            } else {
                top = in.getSystemWindowInsetTop();
                bottom = in.getSystemWindowInsetBottom();
                left = in.getSystemWindowInsetLeft();
                right = in.getSystemWindowInsetRight();
                typing = bottom > dp(120);
            }
            v.setPadding(left, top, right, bottom);
            // While you type there is no room for Bob himself
            if (stage != null) stage.setVisibility(typing || getResources().getConfiguration().screenHeightDp < 480 ? View.GONE : View.VISIBLE);
            if (tabs != null) tabs.setVisibility(typing ? View.GONE : View.VISIBLE);
            if (typing) toTheEnd();
            return in;
        });
        setContentView(root);
        root.setFilterTouchesWhenObscured(true); // no other app can lie over it and borrow your taps
        String locked = kept.getString("secret", "");
        try {
            if (locked.isEmpty()) pairing("");
            else paired(Vault.open(locked));
        } catch (java.security.GeneralSecurityException | IOException | RuntimeException e) {
            pairing("Connect again, please. The old secret cannot be read any more.");
        }
    }

    private void paired(byte[] key) {
        secret = key;
        link = new Link(key);
        root.removeAllViews();
        root.addView(top());
        room = new FrameLayout(this);
        root.addView(room, new LinearLayout.LayoutParams(-1, 0, 1));
        root.addView(tabs = bar());
        open(0);
        look();
    }

    // ---- the call to the PC ----

    /** Ask the PC, and give the answer to `then` on the thread of the interface. */
    private void ask(String question, Answer then) {
        boolean mineToo = !question.equals("state");
        waiting++;
        if (mineToo) wanted++;
        draw();
        Link mine = link;
        byte[] key = secret;
        line.execute(() -> {
            JSONObject got = new JSONObject();
            String wrong = "";
            try {
                got = new JSONObject(call(mine, key, question));
                wrong = got.optString("error");
            } catch (InterruptedException e) {
                return;
            } catch (Exception e) {
                wrong = question.startsWith("say ") ? "No answer from the PC. Look there before you send it again." : "I can't reach your PC.";
            }
            JSONObject answer = got;
            String bad = wrong;
            ui.post(() -> {
                waiting--;
                if (mineToo) wanted--;
                if (mine != link || isDestroyed()) return;
                problem = bad;
                try {
                    if (answer.has("state")) state = answer.getString("state");
                    else state = "";
                    if (answer.has("chat")) keep(answer.getJSONArray("chat"));
                    then.got(answer);
                } catch (JSONException e) {
                    problem = "I did not understand the PC.";
                }
                draw();
            });
        });
    }

    /** First a harmless question, to see that the PC is where it was. So a command is never sent twice. */
    private String call(Link mine, byte[] key, String question) throws Exception {
        String state = locate(mine, key);
        return question.equals("state") ? state : mine.ask(host, question);
    }

    /** Finds the PC again if its address has changed. Gives its state. */
    private String locate(Link mine, byte[] key) throws Exception {
        if (!host.isEmpty()) {
            try {
                return mine.ask(host, "state");
            } catch (IOException e) {
                // It may have another address today
            }
        }
        String found = Link.find(key);
        if (found == null) throw new IOException("not there");
        host = found;
        kept.edit().putString("host", found).apply();
        return mine.ask(host, "state");
    }

    private final Runnable again = this::look;

    /** Every few seconds while the app is open: what Bob is doing, and what was said at the PC. */
    private void look() {
        ui.removeCallbacks(again);
        if (!visible || link == null) return;
        if (waiting == 0) ask("state", o -> {});
        ui.postDelayed(again, problem.isEmpty() ? 3000 : 8000);
    }

    @Override
    protected void onResume() {
        super.onResume();
        visible = true;
        look();
    }

    @Override
    protected void onPause() {
        super.onPause();
        visible = false;
        ui.removeCallbacks(again);
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        line.shutdownNow();
        Link old = link;
        if (old != null) new Thread(old::close).start();
    }

    private void keep(JSONArray chat) {
        said = chat;
        kept.edit().putString("chat", chat.toString()).apply();
    }

    private void send(String text) {
        String command = text.trim().replaceAll("\\s+", " ");
        if (command.isEmpty() || link == null) return;
        if (shown != 0) open(0);
        asks = false;
        JSONArray before = said;
        addLine(command, "");
        ask("say " + command, o -> {
            if (!o.has("answer")) return;
            String answer = o.getString("answer");
            asks = o.optBoolean("ask");
            if (answer.startsWith("In one minute")) {
                shutting = true;
                ui.postDelayed(() -> {
                    shutting = false;
                    draw();
                }, 60_000);
            } else if (answer.startsWith("Cancelled")) shutting = false;
            if (!o.has("chat")) { // Smooth did it alone
                said = before;
                addLine(command, answer);
                keep(said);
            }
        });
    }

    private void addLine(String mine, String his) {
        JSONArray more = new JSONArray();
        for (int i = Math.max(0, said.length() - 29); i < said.length(); i++) more.put(said.opt(i));
        said = more.put(new JSONArray().put(mine).put(his));
        draw();
    }

    // ---- pairing ----

    private TextView note; // what is going on while you connect
    private boolean joining;

    private void pairing(String wrong) {
        root.removeAllViews();
        stage = null;
        tabs = null;
        LinearLayout all = column();
        all.setPadding(dp(28), dp(36), dp(28), dp(28));
        ImageView bob = new ImageView(this);
        bob.setImageResource(R.drawable.bob);
        all.addView(bob, new LinearLayout.LayoutParams(-1, dp(220)));
        all.addView(text("Connect to your PC", 26, R.color.text, true), gap(18));
        all.addView(text("On the PC open Bob, then Phone, and click \u201cShow a code\u201d. Both have to be on the same Wi-Fi.", 15, R.color.soft, false), gap(6));
        all.addView(push("Scan", v -> startActivityForResult(new Intent(this, Scan.class), SCAN)), gap(20));
        TextView paste = push("Paste", v -> paste());
        paste.setBackground(round(R.color.card, 22));
        paste.setTextColor(getColor(R.color.text));
        all.addView(paste, gap(10));
        note = text(wrong, 14, R.color.blue, false);
        all.addView(note, gap(12));
        TextView type = text("Type it instead", 13, R.color.soft, false);
        type.setPadding(0, dp(10), 0, dp(10));
        all.addView(type, gap(8));
        LinearLayout fields = column();
        fields.setVisibility(View.GONE);
        EditText code = field("XXXX-XXXX-XXXX-XXXX");
        code.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS | InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS | InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD);
        code.setTypeface(Typeface.MONOSPACE);
        fields.addView(code);
        EditText where = field("Address of the PC, only if it is not found");
        where.setInputType(InputType.TYPE_CLASS_PHONE);
        fields.addView(where, gap(10));
        fields.addView(push("Connect", v -> connect(code.getText().toString(), where.getText().toString().trim())), gap(10));
        all.addView(fields);
        type.setOnClickListener(v -> {
            type.setVisibility(View.GONE);
            fields.setVisibility(View.VISIBLE);
        });
        ScrollView s = new ScrollView(this);
        s.addView(all);
        root.addView(s, new LinearLayout.LayoutParams(-1, -1));
    }

    /** What you copied on the PC and sent to this phone. */
    private void paste() {
        ClipData c = getSystemService(android.content.ClipboardManager.class).getPrimaryClip();
        String words = c == null || c.getItemCount() == 0 ? "" : String.valueOf(c.getItemAt(0).coerceToText(this));
        String[] t = Link.ticket(words);
        if (t != null) connect(t[0], t[1]);
        else if (Link.secret(words) != null) connect(words, "");
        else note.setText("There is no code to paste. On the PC click Copy, send it to this phone and copy it here.");
    }

    private void connect(String code, String at) {
        byte[] key = Link.secret(code);
        if (key == null) {
            note.setText("The code has 16 letters and numbers.");
            return;
        }
        if (joining) return;
        joining = true;
        note.setText("Looking for your PC\u2026");
        line.execute(() -> {
            String found = at;
            byte[] own = null;
            try {
                if (!at.isEmpty()) own = tryPair(key, at);
                if (own == null) { // the address is not given or not right: look for the PC
                    found = Link.find(key);
                    if (found != null) own = tryPair(key, found);
                }
            } catch (InterruptedException e) {
                return;
            }
            String there = found;
            byte[] mine = own;
            ui.post(() -> {
                joining = false;
                if (isDestroyed()) return;
                if (mine == null) {
                    note.setText("No PC with this code. Codes last ten minutes and work once. Is Smooth running there, are both on the same Wi-Fi, and did you allow Smooth in the Windows firewall?");
                    return;
                }
                host = there;
                try {
                    kept.edit().putString("secret", Vault.lock(mine)).putString("host", there).apply();
                } catch (java.security.GeneralSecurityException | IOException e) {
                    note.setText("This phone could not keep the secret safe. Try again with a new code.");
                    return;
                }
                hideKeyboard();
                paired(mine);
            });
        });
    }

    private static byte[] tryPair(byte[] key, String at) {
        try {
            return Link.pair(key, at);
        } catch (IOException e) {
            return null;
        }
    }

    private void forget() {
        new AlertDialog.Builder(this).setTitle("Disconnect this phone?").setMessage("You need a new code to connect again. Also remove it in Bob's window on the PC.")
            .setPositiveButton("Disconnect", (d, w) -> {
                Link old = link;
                link = null;
                line.execute(old::close);
                kept.edit().clear().apply();
                said = new JSONArray();
                host = problem = shownChat = state = "";
                shown = -1;
                pairing("");
            }).setNegativeButton("Keep", null).show();
    }

    // ---- the frame ----

    private View top() {
        LinearLayout t = row();
        t.setPadding(dp(18), dp(10), dp(18), dp(8));
        ImageView face = new ImageView(this);
        face.setImageResource(R.drawable.face);
        t.addView(face, new LinearLayout.LayoutParams(dp(38), dp(38)));
        LinearLayout words = column();
        words.setPadding(dp(10), 0, 0, 0);
        words.addView(text("Bob", 17, R.color.text, true));
        words.addView(status = text("", 12, R.color.soft, false));
        t.addView(words);
        return t;
    }

    private LinearLayout bar() {
        LinearLayout b = row();
        b.setBackgroundColor(getColor(R.color.side));
        b.setPadding(dp(8), dp(6), dp(8), dp(6));
        for (int i = 0; i < PAGES.length; i++) {
            int n = i;
            LinearLayout tab = column();
            tab.setGravity(Gravity.CENTER);
            tab.setPadding(0, dp(6), 0, dp(6));
            ImageView icon = new ImageView(this);
            icon.setImageResource(ICONS[i]);
            tab.addView(icon, new LinearLayout.LayoutParams(dp(22), dp(22)));
            TextView name = text(PAGES[i], 12, R.color.soft, false);
            name.setGravity(Gravity.CENTER);
            tab.addView(name);
            tab.setOnClickListener(v -> open(n));
            tab.setContentDescription(PAGES[i]);
            b.addView(tab, new LinearLayout.LayoutParams(0, -2, 1));
        }
        return b;
    }

    private void open(int n) {
        if (shown == n) return;
        shown = n;
        hideKeyboard();
        room.removeAllViews();
        stage = null;
        shownChat = "";
        for (int i = 0; i < PAGES.length; i++) {
            LinearLayout tab = (LinearLayout) tabs.getChildAt(i);
            int colour = getColor(i == n ? R.color.blue : R.color.soft);
            tab.setBackground(i == n ? round(R.color.chosen, 14) : null);
            ((ImageView) tab.getChildAt(0)).setColorFilter(colour);
            ((TextView) tab.getChildAt(1)).setTextColor(colour);
            tab.setSelected(i == n);
        }
        if (n == 0) talk();
        else if (n == 1) tasks();
        else {
            page = column();
            page.setPadding(dp(16), dp(4), dp(16), dp(24));
            ScrollView s = new ScrollView(this);
            s.addView(page);
            room.addView(s);
            page.addView(text(PAGES[n].equals("Lists") ? "Lists and reminders" : "Settings", 26, R.color.text, true));
            TextView wait = text("Waking Bob\u2026", 14, R.color.soft, false);
            page.addView(wait, gap(16));
            if (n == 2) ask("lists", o -> {
                if (shown == 2) lists(o);
            });
            else {
                thisPhone();
                ask("settings", o -> {
                    if (shown == 3) settings(o);
                });
            }
        }
        draw();
    }

    @Override
    public void onBackPressed() {
        if (shown > 0) open(0);
        else super.onBackPressed();
    }

    /** What can change at any moment. */
    private void draw() {
        if (link == null || status == null) return;
        boolean busy = wanted > 0;
        String word = busy ? "Working" : !problem.isEmpty() ? "Not connected" : switch (state) {
            case "asleep" -> "Asleep";
            case "phone" -> "Ready";
            case "loading" -> "Waking up";
            case "listening" -> "Listening";
            case "talking" -> "Talking";
            case "idle" -> "Ready";
            case "off" -> "Stopped";
            default -> "Looking for your PC";
        };
        status.setText(problem.isEmpty() ? word : problem);
        if (stage != null) {
            String hint = busy ? "One moment." : !problem.isEmpty() ? "Same Wi-Fi, PC on, Smooth running?" : state.equals("asleep") ? "Just ask. He wakes up if he is needed." : state.isEmpty() ? "" : "Say or type what you need.";
            stage.show(word, hint, "Tap to talk", problem.isEmpty(), busy);
        }
        if (shown == 0) {
            drawChat();
            drawChips();
        }
    }

    // ---- talk ----

    private void talk() {
        LinearLayout all = column();
        all.setPadding(dp(14), 0, dp(14), dp(8));
        stage = new Stage(this);
        stage.setOnClickListener(v -> listen());
        all.addView(stage, new LinearLayout.LayoutParams(-1, 0, 46));
        LinearLayout card = column();
        card.setBackground(round(R.color.card, 20));
        card.setPadding(dp(12), dp(8), dp(12), dp(12));
        LinearLayout.LayoutParams at = new LinearLayout.LayoutParams(-1, 0, 54);
        at.topMargin = dp(10);
        all.addView(card, at);
        LinearLayout head = row();
        head.addView(text("Chat", 17, R.color.text, true), new LinearLayout.LayoutParams(0, -2, 1));
        TextView clear = text("Clear", 13, R.color.soft, false);
        clear.setPadding(dp(12), dp(8), dp(6), dp(8));
        clear.setOnClickListener(v -> new AlertDialog.Builder(this).setMessage("Clear the chat here and on the PC?")
            .setPositiveButton("Clear", (d, w) -> ask("clear", o -> {})).setNegativeButton("Keep", null).show());
        head.addView(clear);
        head.setPadding(dp(8), 0, 0, 0);
        card.addView(head);
        chatScroll = new ScrollView(this);
        chat = column();
        chatScroll.addView(chat);
        card.addView(chatScroll, new LinearLayout.LayoutParams(-1, 0, 1));
        HorizontalScrollView side = new HorizontalScrollView(this);
        side.setHorizontalScrollBarEnabled(false);
        side.addView(chips = row());
        card.addView(side, gap(6));
        LinearLayout bar = row();
        bar.setBackground(round(R.color.field, 24));
        box = new EditText(this);
        box.setHint("Say it your own way, English or \u09ac\u09be\u0982\u09b2\u09be");
        box.setHintTextColor(getColor(R.color.soft));
        box.setTextColor(getColor(R.color.text));
        box.setTextSize(14);
        box.setBackground(null);
        box.setSingleLine();
        box.setImeOptions(EditorInfo.IME_ACTION_SEND);
        box.setPadding(dp(18), dp(12), dp(6), dp(12));
        box.setOnEditorActionListener((v, a, e) -> {
            sendBox();
            return true;
        });
        bar.addView(box, new LinearLayout.LayoutParams(0, -2, 1));
        ImageView go = new ImageView(this);
        go.setImageResource(R.drawable.send);
        go.setPadding(dp(11), dp(11), dp(9), dp(11));
        go.setBackground(round(R.color.blue, 20));
        go.setContentDescription("Send");
        go.setOnClickListener(v -> sendBox());
        LinearLayout.LayoutParams g = new LinearLayout.LayoutParams(dp(40), dp(40));
        g.setMargins(0, dp(4), dp(4), dp(4));
        bar.addView(go, g);
        card.addView(bar, gap(8));
        room.addView(all);
        chipsFor = "";
    }

    private void sendBox() {
        String t = box.getText().toString();
        box.setText("");
        send(t);
    }

    private void listen() {
        Intent i = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
            .putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            .putExtra(RecognizerIntent.EXTRA_PROMPT, "What should Bob do?");
        String language = kept.getString("speech", "en-US");
        i.putExtra(RecognizerIntent.EXTRA_LANGUAGE, language);
        if (deaf(i)) return;
        try {
            startActivityForResult(i, SPEECH);
        } catch (ActivityNotFoundException e) {
            Toast.makeText(this, "This phone has no speech recognition. Use the microphone of your keyboard.", Toast.LENGTH_LONG).show();
        }
    }

    /** The speech window belongs to another app, mostly Google. If that one may not use the microphone, say so and show where to change it. */
    private boolean deaf(Intent speech) {
        android.content.pm.PackageManager all = getPackageManager();
        android.content.pm.ResolveInfo who = all.resolveActivity(speech, android.content.pm.PackageManager.MATCH_DEFAULT_ONLY);
        if (who == null || who.activityInfo == null || "android".equals(who.activityInfo.packageName)) return false;
        String app = who.activityInfo.packageName;
        try {
            String[] asks = all.getPackageInfo(app, android.content.pm.PackageManager.GET_PERMISSIONS).requestedPermissions;
            if (asks == null || !Arrays.asList(asks).contains(android.Manifest.permission.RECORD_AUDIO)) return false;
        } catch (android.content.pm.PackageManager.NameNotFoundException e) {
            return false;
        }
        if (all.checkPermission(android.Manifest.permission.RECORD_AUDIO, app) == android.content.pm.PackageManager.PERMISSION_GRANTED) return false;
        CharSequence name = who.activityInfo.applicationInfo.loadLabel(all);
        new AlertDialog.Builder(this).setTitle(name + " may not use the microphone")
            .setMessage("Bob listens with the speech window of " + name + ". Open its settings, then Permissions > Microphone > Allow. Or just type.")
            .setPositiveButton("Open settings", (d, w) -> startActivity(new Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS, android.net.Uri.fromParts("package", app, null))))
            .setNegativeButton("Type", (d, w) -> {
                if (box != null) box.requestFocus();
            }).show();
        return true;
    }

    @Override
    protected void onActivityResult(int what, int result, Intent data) {
        if (what == SCAN && data != null && link == null) {
            String[] t = Link.ticket(String.valueOf(data.getStringExtra(Scan.FOUND)));
            if (t != null) connect(t[0], t[1]);
            else note.setText(data.getStringExtra(Scan.WRONG));
            return;
        }
        if (what != SPEECH || result != RESULT_OK || data == null) return;
        List<String> heard = data.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS);
        if (heard != null && !heard.isEmpty()) send(heard.get(0));
    }

    private void drawChat() {
        String now = said.toString();
        if (now.equals(shownChat)) return;
        shownChat = now;
        chat.removeAllViews();
        if (said.length() == 0) bubble("Hello, I am Bob. Tap me and talk, or type below. Say it your own way.", false);
        for (int i = 0; i < said.length(); i++) {
            JSONArray one = said.optJSONArray(i);
            if (one == null) continue;
            bubble(one.optString(0), true);
            if (!one.optString(1).isEmpty()) bubble(one.optString(1), false);
        }
        toTheEnd();
    }

    private void toTheEnd() {
        if (chatScroll != null) chatScroll.post(() -> chatScroll.scrollTo(0, chat.getHeight()));
    }

    private void bubble(String words, boolean mine) {
        LinearLayout l = row();
        l.setGravity(mine ? Gravity.END : Gravity.START);
        if (!mine) {
            ImageView face = new ImageView(this);
            face.setImageResource(R.drawable.face);
            LinearLayout.LayoutParams f = new LinearLayout.LayoutParams(dp(28), dp(28));
            f.rightMargin = dp(8);
            l.addView(face, f);
        }
        TextView t = text(words, 14, R.color.text, false);
        if (mine) t.setTextColor(0xffffffff);
        t.setTextIsSelectable(true);
        t.setBackground(round(mine ? R.color.blue : R.color.field, 16));
        t.setPadding(dp(13), dp(8), dp(13), dp(8));
        t.setMaxWidth(getResources().getDisplayMetrics().widthPixels * 2 / 3);
        l.addView(t);
        chat.addView(l, gap(mine ? 10 : 5));
    }

    private String chipsFor = "";

    private void drawChips() {
        String now = asks ? "ask" : shutting ? "shutting" : "usual";
        if (now.equals(chipsFor)) return;
        chipsFor = now;
        chips.removeAllViews();
        String[][] all = asks ? new String[][] {{"Yes", "yes"}, {"No", "no"}}
            : shutting ? new String[][] {{"Cancel shutdown", "cancel shutdown"}}
            : new String[][] {{"Pause", "pause"}, {"Shut down", "shut down"}, {"Quieter", "volume down"}, {"Louder", "volume up"}, {"Mute", "mute"}, {"YouTube", "open youtube"}, TimeZone.getDefault().getOffset(System.currentTimeMillis()) == 6 * 3_600_000 ? new String[] {"Prayer times", "prayer times"} : new String[] {"Weather", "how's the weather"}};
        for (String[] one : all) {
            TextView t = text(one[0], 13, R.color.blue, false);
            t.setBackground(round(R.color.field, 16));
            t.setPadding(dp(14), dp(8), dp(14), dp(8));
            t.setOnClickListener(v -> send(one[1]));
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-2, -2);
            p.rightMargin = dp(6);
            chips.addView(t, p);
        }
    }

    // ---- tasks ----

    private void tasks() {
        List<String[]> all = new ArrayList<>(); // {group} or {say, about}
        int count = 0;
        try (InputStream in = getAssets().open("tasks.json")) {
            ByteArrayOutputStream b = new ByteArrayOutputStream();
            byte[] part = new byte[8192];
            for (int n; (n = in.read(part)) > 0; ) b.write(part, 0, n);
            JSONObject groups = new JSONObject(new String(b.toByteArray(), StandardCharsets.UTF_8));
            for (Iterator<String> k = groups.keys(); k.hasNext(); ) {
                String group = k.next();
                all.add(new String[] {group});
                JSONArray lines = groups.getJSONArray(group);
                for (int i = 0; i < lines.length(); i++, count++) all.add(new String[] {lines.getJSONArray(i).getString(0), lines.getJSONArray(i).getString(1)});
            }
        } catch (IOException | JSONException e) {
            Toast.makeText(this, "The list is broken.", Toast.LENGTH_LONG).show();
        }
        LinearLayout p = column();
        p.setPadding(dp(16), dp(4), dp(16), dp(8));
        p.addView(text(count + " tasks", 26, R.color.text, true));
        p.addView(text("Tap one to put it in the chat. You can also say it differently.", 14, R.color.soft, false), gap(2));
        EditText search = field("Search");
        search.setCompoundDrawablePadding(dp(8));
        p.addView(search, gap(12));
        ListView list = new ListView(this);
        list.setDivider(null);
        list.setBackground(round(R.color.card, 16));
        list.setPadding(dp(6), dp(6), dp(6), dp(6));
        list.setClipToPadding(false);
        List<String[]> now = new ArrayList<>(all);
        BaseAdapter lines = new BaseAdapter() {
            public int getCount() {
                return now.size();
            }

            public Object getItem(int i) {
                return now.get(i);
            }

            public long getItemId(int i) {
                return i;
            }

            public boolean isEnabled(int i) {
                return now.get(i).length == 2;
            }

            public boolean areAllItemsEnabled() {
                return false;
            }

            public View getView(int i, View old, ViewGroup parent) {
                String[] one = now.get(i);
                LinearLayout l = column();
                boolean head = one.length == 1;
                l.setPadding(dp(12), dp(head ? 14 : 7), dp(12), dp(head ? 2 : 7));
                l.addView(text(one[0], head ? 12 : 15, head ? R.color.blue : R.color.text, head));
                if (!head) l.addView(text(one[1], 12, R.color.soft, false));
                return l;
            }
        };
        list.setAdapter(lines);
        list.setOnItemClickListener((a, v, i, id) -> {
            String say = now.get(i)[0];
            open(0);
            box.setText(say.contains("\u2026") ? say.substring(0, say.indexOf('\u2026')) : say);
            box.setSelection(box.length());
            box.requestFocus();
        });
        search.addTextChangedListener(new TextWatcher() {
            public void beforeTextChanged(CharSequence s, int a, int b, int c) {}

            public void onTextChanged(CharSequence s, int a, int b, int c) {}

            public void afterTextChanged(Editable e) {
                String[] words = e.toString().toLowerCase(Locale.ROOT).trim().split("\\s+");
                now.clear();
                String[] head = null;
                for (String[] one : all) {
                    if (one.length == 1) {
                        head = one;
                        continue;
                    }
                    String whole = (one[0] + " " + one[1]).toLowerCase(Locale.ROOT);
                    boolean fits = true;
                    for (String w : words) fits &= whole.contains(w);
                    if (!fits) continue;
                    if (head != null) now.add(head);
                    head = null;
                    now.add(one);
                }
                lines.notifyDataSetChanged();
            }
        });
        LinearLayout.LayoutParams at = new LinearLayout.LayoutParams(-1, 0, 1);
        at.topMargin = dp(10);
        p.addView(list, at);
        room.addView(p);
    }

    // ---- lists ----

    private void lists(JSONObject o) throws JSONException {
        page.removeViews(1, page.getChildCount() - 1);
        if (!o.has("todo")) {
            page.addView(text(problem, 14, R.color.soft, false), gap(16));
            return;
        }
        Answer again = n -> {
            if (shown == 2) lists(n);
        };
        LinearLayout add = row();
        EditText one = field("Add to the list");
        add.addView(one, new LinearLayout.LayoutParams(0, -2, 1));
        TextView plus = push("Add", v -> {
            String t = one.getText().toString().trim();
            if (!t.isEmpty()) ask("add " + t, again);
        });
        LinearLayout.LayoutParams at = new LinearLayout.LayoutParams(-2, -2);
        at.leftMargin = dp(8);
        add.addView(plus, at);
        page.addView(add, gap(14));
        LinearLayout box = card(gap(12));
        JSONArray todo = o.getJSONArray("todo"), times = o.getJSONArray("reminders");
        for (int i = 0; i < todo.length(); i++) {
            String t = todo.getString(i);
            setting(box, t, "", small("Done", v -> ask("done " + t, again)));
        }
        for (int i = 0; i < times.length(); i++) {
            JSONObject r = times.getJSONObject(i);
            String when = new SimpleDateFormat("EEE d MMM, HH:mm", Locale.getDefault()).format(new Date((long) (r.getDouble("at") * 1000)));
            setting(box, r.getBoolean("timer") ? "Timer" : r.getString("text"), when, small("Cancel", v -> ask("cancel " + r.opt("at") + " " + r.optString("text"), again)));
        }
        if (box.getChildCount() == 0) setting(box, "Nothing here yet", "Say \u201cadd milk to my list\u201d or \u201cremind me in 20 minutes to call home\u201d.", null);
    }

    // ---- settings ----

    private void settings(JSONObject o) throws JSONException {
        page.removeViews(1, page.getChildCount() - 1);
        JSONObject s = o.optJSONObject("settings");
        if (s == null) page.addView(text(problem, 14, R.color.soft, false), gap(16));
        else {
            page.addView(text("Bob on the PC", 14, R.color.text, true), gap(14));
            LinearLayout box = card(gap(6));
            TextView level = text(s.getInt("volume") + "%", 13, R.color.blue, true);
            setting(box, "His voice", "How loud he talks at the PC", level);
            SeekBar bar = new SeekBar(this);
            bar.setMax(100);
            bar.setProgress(s.getInt("volume"));
            bar.setPadding(dp(18), dp(4), dp(18), dp(14));
            bar.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
                public void onProgressChanged(SeekBar b, int v, boolean byYou) {
                    level.setText(v + "%");
                }

                public void onStartTrackingTouch(SeekBar b) {}

                public void onStopTrackingTouch(SeekBar b) {
                    ask("set volume " + b.getProgress(), n -> {});
                }
            });
            box.addView(bar);
            toggle(box, s, "whisper", "Whisper mode", "No voice and no beeps at the PC");
            toggle(box, s, "greeting", "Greet me when he starts", "");
            toggle(box, s, "wake", "Listen for \u201cHey Bob\u201d", "At the PC, while all of him is open");
            toggle(box, s, "popup", "Come up when I call him", "");
            toggle(box, s, "bangla", "Bangla commands", "");
            choice(box, s, "main_browser", "Browser", new String[][] {{"windows", "The one Windows uses"}, {"brave", "Brave"}, {"edge", "Edge"}});
            choice(box, s, "video", "Videos open", new String[][] {{"full", "Full screen"}, {"window", "In a window"}, {"corner", "In the corner"}});
        }
        thisPhone();
    }

    private void thisPhone() {
        page.addView(text("This phone", 14, R.color.text, true), gap(14));
        LinearLayout box = card(gap(6));
        String[][] languages = {{"en-US", "English"}, {"bn-BD", "\u09ac\u09be\u0982\u09b2\u09be"}};
        TextView speech = small("", null);
        Runnable name = () -> speech.setText(kept.getString("speech", "en-US").startsWith("bn") ? languages[1][1] : languages[0][1]);
        name.run();
        speech.setOnClickListener(v -> {
            kept.edit().putString("speech", kept.getString("speech", "en-US").startsWith("bn") ? "en-US" : "bn-BD").apply();
            name.run();
        });
        setting(box, "I speak", "For the talk button. Tap to change.", speech);
        setting(box, "Your PC", host.isEmpty() ? "Not found yet" : host, null);
        setting(box, "Disconnect this phone", "It forgets the code and the chat.", small("Disconnect", v -> forget()));
    }

    private void toggle(LinearLayout box, JSONObject s, String key, String title, String about) {
        Switch w = new Switch(this);
        w.setChecked(s.optBoolean(key));
        w.setContentDescription(title);
        w.setOnCheckedChangeListener((b, on) -> ask("set " + key + " " + (on ? 1 : 0), o -> {}));
        setting(box, title, about, w);
    }

    private void choice(LinearLayout box, JSONObject s, String key, String title, String[][] all) {
        TextView t = small("", null);
        for (String[] one : all) if (one[0].equals(s.optString(key))) t.setText(one[1]);
        t.setOnClickListener(v -> {
            String[] names = new String[all.length];
            for (int i = 0; i < all.length; i++) names[i] = all[i][1];
            new AlertDialog.Builder(this).setTitle(title).setItems(names, (d, i) -> {
                t.setText(names[i]);
                ask("set " + key + " " + all[i][0], o -> {});
            }).show();
        });
        setting(box, title, "", t);
    }

    // ---- parts ----

    private int dp(float n) {
        return Math.round(n * getResources().getDisplayMetrics().density);
    }

    private LinearLayout column() {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        return l;
    }

    private LinearLayout row() {
        LinearLayout l = new LinearLayout(this);
        l.setGravity(Gravity.CENTER_VERTICAL);
        return l;
    }

    private LinearLayout.LayoutParams gap(int above) {
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-1, -2);
        p.topMargin = dp(above);
        return p;
    }

    private TextView text(String words, int size, int colour, boolean bold) {
        TextView t = new TextView(this);
        t.setText(words);
        t.setTextSize(size);
        t.setTextColor(getColor(colour));
        if (bold) t.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        return t;
    }

    private Drawable round(int colour, int corner) {
        GradientDrawable d = new GradientDrawable();
        d.setColor(getColor(colour));
        d.setCornerRadius(dp(corner));
        return d;
    }

    private EditText field(String hint) {
        EditText e = new EditText(this);
        e.setHint(hint);
        e.setHintTextColor(getColor(R.color.soft));
        e.setTextColor(getColor(R.color.text));
        e.setTextSize(15);
        e.setSingleLine();
        e.setBackground(round(R.color.card, 14));
        e.setPadding(dp(16), dp(12), dp(16), dp(12));
        return e;
    }

    private TextView push(String words, View.OnClickListener action) {
        TextView t = text(words, 15, R.color.text, true);
        t.setTextColor(0xffffffff);
        t.setGravity(Gravity.CENTER);
        t.setBackground(new RippleDrawable(ColorStateList.valueOf(0x33ffffff), round(R.color.blue, 22), null));
        t.setPadding(dp(20), dp(12), dp(20), dp(12));
        t.setOnClickListener(action);
        return t;
    }

    private TextView small(String words, View.OnClickListener action) {
        TextView t = text(words, 13, R.color.text, true);
        t.setBackground(round(R.color.field, 16));
        t.setPadding(dp(14), dp(8), dp(14), dp(8));
        t.setOnClickListener(action);
        return t;
    }

    private LinearLayout card(LinearLayout.LayoutParams at) {
        LinearLayout c = column();
        c.setBackground(round(R.color.card, 16));
        page.addView(c, at);
        return c;
    }

    private void setting(LinearLayout box, String title, String about, View control) {
        LinearLayout l = row();
        l.setPadding(dp(18), dp(12), dp(14), dp(12));
        LinearLayout words = column();
        words.addView(text(title, 15, R.color.text, false));
        if (!about.isEmpty()) words.addView(text(about, 12, R.color.soft, false));
        l.addView(words, new LinearLayout.LayoutParams(0, -2, 1));
        if (control != null) l.addView(control);
        box.addView(l);
    }

    private void hideKeyboard() {
        View v = getCurrentFocus();
        if (v != null) getSystemService(InputMethodManager.class).hideSoftInputFromWindow(v.getWindowToken(), 0);
    }
}
