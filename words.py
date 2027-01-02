# Your own words: turns "can you make it a bit louder" into "volume up", and finds the closest command for the rest.
import re
from difflib import SequenceMatcher
from functools import lru_cache
from math import log

# Words around a command that change nothing
BEFORE = re.compile(r"^(?:(?:hey|ok|okay|please|kindly|just|now|quickly|maybe|so|and|um|uh|well|bob|sir|go ahead and|go and|let's|let us|try to|help me(?= \w+ \w)|"
                    r"(?:can|could|will|would) (?:you|we|i)|i(?:'d| would) like(?: you)? to|i (?:want|need)(?: you)? to|i wanna|i'd love to|i (?:have|got) to|"
                    r"is it possible to|do me a favou?r and|you (?:can|should|need to|have to)|why don't you|make sure to|let me|get me|no(?= (?:don't|do not|dont|cancel|stop) )|oh|oops|hold on|wait|(?:a|just a) (?:bit|little)(?= (?:louder|quieter|more|less|brighter|darker|softer))) )+")
AFTER = re.compile(r"(?: (?:please|now|right now|for me|for a (?:bit|moment|second|minute)|a (?:bit|little|little bit|tad)|a bit more|some more|quickly|real quick|"
                   r"immediately|thanks|thank you|bob|sir|man|bro|ok|okay|again please|if you can|will you|would you|can you|then))+$")
SOUND = r"(?:the |my |this |that )?(?:pc |computer |system )?(?:volume|sound|audio|music|speakers?|movie|film|video|song)"
LEVEL = (r"((?:\d+|zero|ten|eleven|twelve|(?:thir|four|fif|six|seven|eigh|nine)teen|(?:twen|thir|for|fif|six|seven|eigh|nine)ty|hundred)(?: \w+)?)"
         r"(?: percent)?")
MACHINE = r"(?:the |my |this )?(?:pc|computer|laptop|machine|system|windows)"
THING = r"(?:the |this |that |my )?(?:music|songs?|videos?|movies?|films?|show|episode|player|what(?:'s| is) (?:playing|on)|it|this|that|playback)"

# (your words, the command). The whole sentence has to fit. \1 is what you said in that place.
SAME = (
    # sound
    (rf"(?:make|set|put|turn|bring) {SOUND} (?:to|at|on|up to|down to)? ?(?:the )?(?:max|maximum|full|highest|loudest|top)|(?:max|maximum|full|highest) (?:volume|sound)|{SOUND} to (?:the )?(?:max|maximum|top)|(?:the )?loudest(?: possible)?|as loud as possible|turn it all the way up", "volume 100"),
    (rf"(?:make|set|put|turn|bring|change|volume|sound)(?: {SOUND}| it)?(?: up| down)?(?: to| at| on)? {LEVEL}", r"volume \1"),
    (rf"(?:make|turn|get|put|bring)(?: {SOUND}| it)? (?:louder|up|higher)|(?:turn|crank|pump|bring) (?:up {SOUND}|it up)|(?:increase|raise|boost|up) {SOUND}|(?:much |more )?louder|more (?:volume|sound)|(?:i )?(?:can't|can not|cannot|can barely|can hardly) hear(?: it| anything| this| that| the \w+)?|(?:it's|it is|that's|this is|{SOUND} is) too (?:quiet|low|silent|soft)|{SOUND} (?:higher|louder|up)", "volume up"),
    (rf"(?:make|turn|get|put|bring)(?: {SOUND}| it)? (?:quieter|down|lower|softer|less loud)|(?:turn|bring) down {SOUND}|(?:decrease|lower|reduce|drop) (?:{SOUND}|it)|(?:much |more )?(?:quieter|softer)|(?:less|not so|not that) (?:volume|sound|loud|noise)|(?:it's|it is|that's|this is|{SOUND} is) too loud|too loud|{SOUND} (?:lower|quieter|down)", "volume down"),
    (r"(?:turn|switch|kill|cut|shut) (?:off )?(?:the |my )?(?:sound|audio|volume|speakers?)(?: off| out)?|(?:make|keep) (?:it|the (?:pc|computer)) (?:silent|quiet)|(?:no|stop the) (?:sound|noise|audio)(?: now)?|silence(?: it| the (?:pc|computer))?", "mute the sound"),
    (r"(?:turn|switch|put|bring|get|give me) (?:the |my )?(?:sound|audio|volume|speakers?) (?:back(?: on)?|on)(?: again)?|(?:turn|switch) (?:back )?on (?:the )?(?:sound|audio|speakers?)|sound on(?: again)?", "unmute the sound"),
    (r"(?:what(?:'s| is)|how (?:high|loud|much) is|tell me|check) (?:the |my )?(?:volume|sound)(?: level)?(?: at| set to| on)?", "how loud is it"),
    (r"(?:set |put |turn |make )?(?:it |the )?(?:to |at )?half(?: the)? (?:volume|sound)", "volume 50"),
    # music and video
    (rf"(?:pause|hold|freeze|stop)(?: {THING})? (?:for now|there|for (?:a|one) (?:second|sec|minute|moment|bit))|pause(?: {THING})?|(?:hold|freeze) {THING}", "pause the music"),
    (rf"(?:resume|continue|unpause|un pause|keep playing|carry on(?: with)?|start)(?: {THING})(?: again)?|play(?: {THING})?(?: again| on)?|(?:resume|continue|unpause|un pause|keep playing|keep going|carry on|press play|hit play)", "resume the music"),
    (rf"(?:stop|end|quit|turn off|switch off|shut off|shut|close|kill) (?:playing )?{THING}(?: off| down)?|stop playing(?: {THING})?|(?:no more|enough) (?:music|songs?|videos?)|turn (?:the )?(?:music|song|video) off", "stop the music"),
    (r"(?:go to |play |put on |skip to |give me |switch to |change to )?(?:the )?(?:next|another|a different)(?: one| song| track| video)|(?:change|skip) (?:the |this )?(?:song|track|music|video|one|it)|i (?:don't|do not) like (?:this|that|the)(?: song| one| track| music)?|(?:play )?something (?:else|different)|next|i(?:'m| am) (?:bored|sick|tired) of this(?: song| one| music)?", "next song"),
    (r"(?:go (?:back )?to |play |put on )?(?:the )?(?:previous|last|earlier)(?: one| song| track| video)|(?:go to |play )?the (?:song|one|track|video) before(?: this| that)?|(?:one |a )?(?:song|track) back|play (?:the last one|that) again", "previous song"),
    # power
    (rf"(?:shut ?down|power down|power off)(?: {MACHINE})?|(?:switch off|turn off|shut off|kill) {MACHINE}|(?:shut|switch|turn|power) (?:{MACHINE}|everything) (?:down|off)|(?:shut ?down|turn off|switch off) everything|shut ?down {MACHINE}", "shut down the pc"),
    (rf"(?:restart|reboot|re start)(?: {MACHINE})?|(?:do |make )?a (?:restart|reboot)|(?:start|boot|turn) {MACHINE} (?:again|off and on(?: again)?)", "restart the pc"),
    (rf"(?:cancel|stop|abort|forget|undo|never ?mind|don't|do not|dont)(?: about)? ?(?:the |my )?(?:shut ?down|restart|reboot|shutting down|restarting)(?: {MACHINE})?|(?:don't|do not|dont) (?:turn|switch|shut|power) (?:off |down )?{MACHINE}(?: off| down)?|(?:keep|leave) {MACHINE} (?:on|running)", "cancel shutdown"),
    (rf"(?:put|send|make|let) {MACHINE} (?:go )?(?:to )?sleep|(?:hibernate|sleep)(?: {MACHINE})?|{MACHINE} (?:go to )?sleep", "put the pc to sleep"),
    (rf"lock (?:{MACHINE}|everything|the screen|my screen|it up|up)|(?:log|sign) me out", "lock the pc"),
    (r"(?:turn|switch|make|put) (?:the |my )?(?:screen|monitor|display) (?:off|black|to sleep)|(?:turn|switch|shut) off (?:the |my )?(?:screen|monitor|display)", "turn off the screen"),
    # screen
    (r"(?:the |my )?(?:screen|display|monitor|it)(?:'s| is)? too (?:bright|light)|(?:lower|reduce|decrease|turn down|drop) (?:the |my )?(?:screen )?brightness|(?:turn|make|bring) (?:the |my )?(?:screen |display )?(?:brightness )?(?:down|lower|darker|dimmer|less bright)|(?:make )?(?:it |the screen )?(?:less bright|darker|dimmer)|make it (?:less bright|darker|dimmer)|(?:lower|reduce|decrease|turn down|dim) (?:the |my )?(?:screen|display|monitor)(?: brightness)?", "make the screen darker"),
    (r"(?:the |my )?(?:screen|display|monitor|it)(?:'s| is)? too (?:dark|dim)|(?:increase|raise|turn up|boost) (?:the |my )?(?:screen )?brightness|(?:turn|make|bring) (?:the |my )?(?:screen |display )?brightness (?:up|higher)|(?:make )?(?:it |the screen )?brighter|(?:a )?brighter screen|more brightness|make it brighter", "make the screen brighter"),
    (r"(?:take|make|grab|capture|get|do)(?: me)? (?:a )?(?:picture|photo|(?:screen )?capture|image|snap ?shot|screen ?shot|screen grab|shot)(?: of)?(?: my| the| this)?(?: screen| monitor)?|(?:capture|grab|snap) (?:a picture of )?(?:the |my |this )?(?:screen|monitor)|screen ?shot(?: this| that| it| the screen)?", "take a screenshot"),
    (r"(?:open|show|see|view|let me see|bring up)(?: me)? (?:the |my |that )?(?:last |latest )?(?:screen ?shot|picture you took)", "open the screenshot"),
    (r"(?:(?:show|open|see|find|where are|view|let me see)(?: me)?) (?:all )?(?:of )?(?:my |the )?screen ?shots", "open the screenshots folder"),
    (r"(?:turn|make|switch|set)(?: everything| it| the pc| windows| back)*(?: to)?(?: the)? dark(?: mode| theme)?(?: again)?|go dark|dark|(?:go back to |dark )(?:the )?(?:dark )?(?:mode|theme)", "turn on dark mode"),
    (r"(?:turn|make|switch|set|go)(?: everything| it| the pc| windows| back)*(?: to)?(?: the)? (?:light|white|bright)(?: mode| theme)?(?: again)?", "turn on light mode"),
    # lists, notes, time
    (r"(?:put|write|throw) (.+?) (?:on|in|onto|to) (?:the |my )?(?:to ?do |shopping |task )?list|(?:i|we) (?:need|have|got) to (?:buy|get) (.+)|(?:buy|get) (milk|eggs|bread|.+ from the (?:shop|store))|don't (?:let me )?forget (?:to buy )?(.+)|don't let me forget (.+)", r"add \1 to my list"),
    (r"(?:delete|clear|empty|wipe|remove) (?:everything|all)(?: from| on| in| off)? (?:the |my )?(?:\w+ )?list|(?:clear|empty|wipe|delete) (?:the |my )?(?:to ?do |shopping |task )?list(?: clean)?", "clear my list"),
    (r"(?:what(?:'s| is| are)|read|show me|tell me)(?: left)?(?: on)? (?:the |my )(?:to ?do(?:s| list)?|list|tasks?|things to do|shopping list)(?: for)?(?: today)?|what (?:do|should) i (?:need|have|got)? ?(?:to )?do(?: today)?", "what's on my list"),
    (r"(?:set )?(?:a |the )?(?:timer|countdown|count ?down|alarm)(?: on)?(?: for| of| in| to)? (.+)|(?:set|put|start) (?:an |a |the )?(?:alarm|timer) for (.+)|(?:put|start) (?:a |the )?timer on for (.+)|([\w ]+ (?:second|minute|hour)s?) timer|remind me in ([\w ]+ (?:second|minute|hour)s?)|(?:wake|call|alert|tell|warn|ping|buzz) me (?:up )?(?:in|after) ([\w ]+ (?:second|minute|hour)s?)|(?:set|start|make|give me|run) (?:a |an |me a )?([\w ]+ (?:second|minute|hour))s? (?:timer|countdown|alarm)|give me ([\w ]+ (?:second|minute|hour)s?)", r"set a timer for \1"),
    (r"(?:in|after) (.+? (?:second|minute|hour)s?) (?:remind|tell|ask|alert) me (?:to|that|about) (.+)", r"remind me in \1 to \2"),
    (r"at ([\d ]+(?:am|pm|a m|p m)?) (?:remind|tell) me (?:to|that|about) (.+)", r"remind me at \1 to \2"),
    (r"(?:tell|ask|alert|notify) me to (.+) (in|at) (.+)", r"remind me to \1 \2 \3"),
    (r"(?:cancel|stop|delete|clear|remove|get rid of|forget about|forget|drop)(?: all)?(?: of)?(?: the| my| these)? reminders?|i (?:don't|do not) (?:need|want) (?:the|my|any) reminders?(?: anymore| any more)?|no more reminders", "cancel my reminders"),
    (r"(?:cancel|stop|end|delete|kill|get rid of|forget)(?: the| my)? (?:timer|countdown|alarm)", "cancel my timers"),
    (r"(?:do i have|are there|what|which|show|any|what are)(?: me)?(?: any| my| the)* reminders?(?: do i have| are there| waiting)?|(?:list|read) (?:the |my )?reminders|what did i (?:ask|tell) you to remind me(?: of| about)?", "what are my reminders"),
    (r"(?:remember|keep in mind|don't forget|write a note|make a note|take a note|new note|jot down|put down)(?: that| saying| about)? (.+)", r"note that \1"),
    (r"(?:what did i (?:write|note)(?: down)?|what(?:'s| is| are)(?: in| on)? my notes?|what notes (?:do i have|are there)|(?:show|read|tell)(?: me)?(?: what(?:'s| is) in)? my notes)", "read my notes"),
    (r"(?:delete|remove|forget|erase|scrap) (?:the|that|my)(?: last| latest)? note(?: i just (?:made|wrote))?", "delete my last note"),
    (r"(?:do you (?:have|know)|what(?:'s| is)|how late is|tell me(?: what)?|got|check)(?: it| the)?(?: current)? ?time(?: it is| is it)?|how late is it", "what time is it"),
    (r"(?:what|which) day is (?:it|today|this)(?: today)?|what(?:'s| is) the day(?: today)?|(?:tell me )?(?:today's|the) date(?: today)?", "what's the date"),
    (r"(?:start|begin|run|reset|open)(?: the| a| my)? (?:stop ?watch|timing)|time me", "start the stopwatch"),
    (r"(?:stop|end|finish|halt)(?: the| my)? (?:stop ?watch|timing)", "stop the stopwatch"),
    # look up
    (r"(?:google|look up|find out about|look for|search up|search (?:the )?(?:web|internet|net|online) for|research|tell me (?:more )?about|what do you know about|find (?=.+ (?:online|on google|on the (?:web|internet))$)|(?:search|look on|check) (?:the )?(?:web|internet|google|online|net) for|search(?: on)? google for) (?!this|that|my |the (?:time|date|day|weather|volume))(.+?)(?: online| on google| on the (?:web|internet))?", r"search for \1"),
    (r"(?:how do (?:you|i|we) say|say|what(?:'s| is)|translate) (.+) (?:in|to|into) (?:bangla|bengali)", r"translate \1"),
    (r"(?:how(?:'s| is) |what(?:'s| is) |tell me |check )?(?:the )?weather (?:over |down |like )?(?:in|for|at) (.+)|(?:is it|will it)(?: be)? (?:rain|raining|cold|hot|sunny|warm)(?:ing)? in (.+)|how (?:cold|hot|warm) is it in (.+)", r"weather in \1"),
    (r"(?:is it|will it)(?: be)? (?:rain|raining|cold|hot|sunny|warm|snowing)(?: outside| out| today| tomorrow)?|(?:what(?:'s| is)|how(?:'s| is)) it (?:like )?outside|(?:tell me|check|show me) the (?:weather|forecast)|how (?:cold|hot|warm) is it(?: outside)?|do i need an? (?:umbrella|jacket|coat)", "how's the weather"),
    (r"how (?:do|can) (?:i|we) get to (.+)|(?:take me|bring me|guide me|drive) to (.+) on (?:the |google )?maps?|(?:where is|show me) (.+) on (?:the |google )?maps?|(?:route|way|navigation) to (.+)", r"directions to \1"),
    (r"(?:when|what time) (?:is|are)(?: the)?(?: next)? (?:prayers?|namaz|salah|salat)(?: times?)?(?: today)?|(?:show me|tell me|open|what are)(?: the| today's)? (?:prayer|namaz|salah|salat) times?(?: today)?|next prayer", "prayer times"),
    # Bob himself
    (r"(?:stop (?:making (?:noise|sounds?)|talking)|don't (?:talk|speak)|be (?:silent|quiet)|no (?:talking|voice)|keep quiet)(?: and)?(?: just| only)*(?: write(?: it)?| text)|only write|write only|just write", "whisper mode"),
    (r"(?:stop whispering|(?:you can )?(?:use your voice|talk normally|speak normally)(?: again| out loud)?|whisper no more)", "whisper mode off"),
    (r"say something funny|(?:tell|say|know|hear|got|want|give)(?: me| us)?(?: a| another| any| some)? (?:good )?(?:jokes?|funny)|do you know (?:a|any) jokes?|cheer me up", "tell me a joke"),
    (r"what (?:are|do) (?:you|your) ?(?:commands|know|understand|do)?|(?:what|show me what|tell me what|which things) (?:you can|can you|do you) do|(?:list|show|tell)(?: me)? (?:everything|all) you (?:can do|know)|(?:show|list|what are)(?: me)?(?: all)? ?(?:the |your )?(?:commands|tasks you know)", "what can you do"),
    (r"(?:show|open|bring up|give me|see)(?: me)?(?: the| a| all)?(?: the| your)? commands", "what can you do"),
    # apps, pages
    (r"(?:start|launch|run|open|play|begin|fire up)(?: up)? (?:my |the |our )game", "open the game"),
    (r"(?:go (?:on|onto|to)|take me to|bring me to|bring up|watch|visit|show me|give me|get me|get|put|put on|start|launch|i want) (?:the )?({sites})(?: up| on)?(?: website| page| site)?|check (?:my |the )?({sites})|(?:my )?({sites})", r"open \1"),
    (r"(?:get rid of|shut|exit|leave|end|kill|i(?:'m| am) done with|done with|no more|close)(?: the| my)? ({sites})(?: tab| page| window| site)?", r"close \1"),
    (r"(?:shut|get rid of|kill|end) (?:the |my |this |that )?(window|tab)", r"close this \1"),
    (r"close (?:what(?:'s| is) in front|(?:this|that) thing|this|it|that)", "close this window"),
    # any song, after everything else that can be put on
    (r"(?:put on|start playing|play me|(?:i )?feel like (?:listening to|hearing)|listen to|hear|let me (?:hear|listen to))(?: some| a bit of| the song| a song called| me)? (?!me$|it$|that$|this$|you$)(.+?)(?: music)?(?: on)?", r"play \1"),
    (r"play me (?:some )?(.+)|play some (.+)|(?!no |the |my |any )(\w+(?: \w+)?) music|play (?:something|songs?|music|a song|anything) (?:by|from|of) (.+)|put (?:some )?(?!this|that|it|the |my )(.+) on", r"play \1"),
)

# The closest command is found by its words. These mean the same.
MEANS = {word: one for one, words in {
    "pc": "computer laptop machine", "open": "show display bring see view launch start get give run find", "close": "shut quit exit end",
    "folder": "folders directory", "screen": "monitor display", "picture": "pictures photo photos image images", "video": "videos movie movies film",
    "settings": "setting options option preferences", "wifi": "wi-fi wireless", "internet": "online connection", "off": "down", "program": "app apps programs application",
    "memory": "ram", "processor": "cpu", "minimise": "minimize hide shrink", "maximise": "maximize enlarge bigger", "delete": "remove erase",
    "refresh": "reload", "space": "storage room", "song": "music track songs", "download": "downloads downloaded", "trash": "bin recycle",
    "wallpaper": "background", "update": "updates", "notification": "notifications", "reminder": "reminders", "note": "notes", "window": "windows",
    "command": "commands", "previous": "before last earlier", "next": "after other another", "top": "start beginning", "bottom": "end",
    "screenshot": "screenshots", "big": "size large", "check": "how", "tab": "tabs", "page": "site website", "back": "again",
}.items() for word in words.split()}
EMPTY = {*"the a an my this that it is i me to of on in for do does you your can what's whats what which are be have has at with some so very "
         "please and there here much many how not all up tell want need now".split()}
# More ways to say a command, for the closest match
WAYS = {
    "open downloads": "downloads folder; where my downloads go", "open pictures": "my pictures; my photos", "open this pc": "my computer; all my drives; my disks", "go up": "one folder up; folder above; up one level; parent folder",
    "open my last download": "what i just downloaded; newest download; the file i downloaded", "what's in this folder": "files in this folder; list these files",
    "how big is this folder": "size of this folder; space this folder takes", "open file explorer": "file manager; my files",
    "what is open": "programs running; open apps; what is running", "open wi-fi settings": "connect to wifi", "open bluetooth settings": "bluetooth; connect bluetooth; pair a device",
    "open sound settings": "change audio; audio options", "open display settings": "change my screen; change resolution", "open wallpaper settings": "pick another wallpaper; change wallpaper; new wallpaper", "open mouse settings": "mouse speed; change the mouse",
    "open update settings": "check for updates; update windows", "open notification settings": "change notifications", "open keyboard settings": "change the keyboard",
    "minimise this": "put window down; minimise window; window go away; window out of the way", "maximise this": "window huge; window full size; make window bigger; biggest window", "restore this": "make the window smaller; normal size window",
    "close this window": "get rid of window; close what i am looking at", "show the desktop": "clear the screen of windows; go to desktop; minimise all windows",
    "bring everything back": "windows back; all windows back", "switch window": "other window; change window; swap windows",
    "keep this on top": "pin on top of everything; window always above; always visible; stay in front", "stop keeping it on top": "not always on top; stop staying in front",
    "tile my windows": "windows next to each other; arrange windows; both windows side by side",
    "new tab": "one more tab; fresh tab; another tab; empty tab", "bring the tab back": "closed tab; tab i closed; restore tab", "next tab": "tab to the right; go one tab on", "previous tab": "tab to the left; tab before; tab back",
    "refresh the page": "load page again; page is stuck", "go back": "page before; take me back; where i was before", "go forward": "page after",
    "zoom in": "page bigger; can't read too small; bigger letters; enlarge the page", "zoom out": "page smaller; page too big; smaller letters",
    "go to the top": "scroll to the very top; up to the beginning of the page", "go to the bottom": "all the way down; scroll to the very end; end of the page", "scroll down": "go down a bit; move down the page; further down",
    "scroll up": "move up the page; further up", "full screen": "fullscreen; whole screen; fill the screen",
    "copy that": "copy text; copy selected", "paste that": "paste here; put in what i copied; insert the copied text", "cut that": "cut the text",
    "undo": "undo last thing; take that back; reverse that; i made a mistake", "redo": "do it again after undo; bring back what i undid", "select everything": "select whole text; select all of it; mark everything",
    "save this": "save document; save file; save my work", "print this": "print the document; print the page", "press enter": "enter key", "delete the last word": "remove the word i just typed",
    "read the clipboard": "what did i copy; what is copied", "how much battery is left": "battery doing; check battery", "how busy is the processor": "processor usage; processor load; is the pc working hard",
    "how much memory is in use": "check memory; memory full; free memory", "what uses the most memory": "program eats memory; program taking all the memory; why is memory full; what is slowing down the pc",
    "how much space is left": "disk full; free space; check storage; space on the disk", "how long has the pc been on": "when did i turn the pc on; pc running how long; pc uptime",
    "which wi-fi is this": "wifi name; what wifi connected to; name of my network; which network connected to", "what's my ip address": "my ip; ip address", "is the internet working": "check internet; internet connection; wifi down; internet down", "which wi-fi is this": "wifi name; what wifi connected to; name of my network",
    "how big is my screen": "screen resolution; screen size", "what's this pc called": "name of this pc", "which windows is this": "windows version", "flip a coin": "throw coin; toss coin; coin flip",
    "roll a dice": "dice roll; throw dice", "open my notes": "notes file", "how many apps do i have": "number of installed programs",
    "open on-screen keyboard": "keyboard on the screen", "open camera": "turn on camera; webcam", "how many days until 25 december": "days until christmas",
}
# These ask first when he is not certain
CAREFUL = re.compile(r"shut down|restart|sleep|lock the|clear|delete|close|cancel|quit|cut |stop the music|game")
SURE, MAYBE = 0.8, 0.5


@lru_cache(1)
def same():
    import jobs
    sites = "|".join(sorted(map(re.escape, jobs.SITES), key=len, reverse=True))
    return [(re.compile(pattern.replace("{sites}", sites)), command) for pattern, command in SAME]


def bare(command):
    # Without the words around it
    before = None
    while before != command:
        before = command
        command = AFTER.sub("", BEFORE.sub("", command)).strip()
        command = re.sub(r" (?:a (?:little )?bit|a little|way|much)(?= (?:louder|quieter|brighter|darker|softer|higher|lower|more|less)\b)", "", command)
    return command


def rewrite(command):
    # The command he knows for your own words, or None
    for words in dict.fromkeys((command, bare(command))):
        for pattern, known in same():
            found = pattern.fullmatch(words)
            if found:
                for n, yours in enumerate((g for g in found.groups() if g), 1):
                    known = known.replace(f"\\{n}", yours)
                return known
    words = bare(command)
    return words if words and words != command else None


NOT = re.compile(r"\b(?:don't|do not|dont|never|not|no|stop|cancel|without)\b")


def inside(command):
    # A command he knows at the end of a longer sentence: "my eyes hurt, the screen is too bright"
    said = command.split()
    for start in range(1, len(said) - 1):
        rest = " ".join(said[start:])
        if NOT.search(" ".join(said[:start])):
            return None
        for pattern, known in same():
            if "\\1" not in known and pattern.fullmatch(rest):
                return known
    return None


def parts(text):
    words = [MEANS.get(w, w) for w in re.findall(r"[a-z0-9'-]+", text.lower().replace("wi-fi", "wifi").replace("wi fi", "wifi").replace("full screen", "fullscreen"))]
    return tuple(dict.fromkeys(words))


@lru_cache(1)
def book():
    # [(the command, the words of one way to say it)], and how much each word tells
    import skills
    lines = [(words, parts(words)) for words in skills.sayings()]
    for say, ways in WAYS.items():
        lines += [(say, parts(way)) for way in ways.split("; ")]
    seen = {}
    for say, words in lines:
        for word in words:
            seen.setdefault(word, set()).add(say)
    count = len({say for say, _ in lines})
    weight = {word: 0.15 if word in EMPTY else 0.3 + log(count / len(says)) / log(count) for word, says in seen.items()}
    return lines, weight


@lru_cache(4096)
def like(one, other):
    # 1 for the same word, a little less for one that was only misheard
    if one == other:
        return 1
    if min(len(one), len(other)) < 4 or one[0] != other[0]:
        return 0
    close = SequenceMatcher(None, one, other, autojunk=False).ratio()
    return close if close >= 0.8 else 0


def closest(command, count=3):
    # [(how sure, the command)], the best first
    lines, weight = book()
    heard = parts(bare(command))
    if not any(word not in EMPTY for word in heard):
        return []
    scores = {}
    mine = sum(weight.get(w, 0.15 if w in EMPTY else 0.9) for w in heard)
    for say, words in lines:
        both = sum(weight[w] * max(like(w, h) for h in heard) for w in words)
        score = 2 * both / (mine + sum(weight[w] for w in words))
        scores[say] = max(score, scores.get(say, 0))
    return sorted(((score, say) for say, score in scores.items()), reverse=True)[:count]


def guess(command):
    # (the command, or None; what to ask about instead)
    end = inside(command)
    if end:
        return None, [end]
    ranked = closest(command)
    if NOT.search(command):  # never the opposite of what you said
        ranked = [(score, say) for score, say in ranked if say.startswith("cancel") or not CAREFUL.search(say)]
    if not ranked or ranked[0][0] < MAYBE:
        return None, []
    first, say = ranked[0]
    second = ranked[1][0] if len(ranked) > 1 else 0
    against = re.match(r"(?:don't|do not|dont|never|stop|no)\b", command) and not say.startswith(("stop", "cancel"))
    if first >= SURE and first - second >= 0.1 and not CAREFUL.search(say) and not against:
        return say, []
    return None, [s for score, s in ranked if score >= max(MAYBE, first - 0.25)]
