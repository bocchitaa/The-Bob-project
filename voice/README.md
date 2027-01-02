# Give Bob a voice

Put your sound files in the folder `voice`. All at once is fine, and you don't have to restart him.

**Where it is:** in the zip next to the setup, or later in Bob's window under Voice > Open folder.
Fill it before you install and the setup takes everything along.

## Where the files go
**Files named after the line** go straight into `voice`. Bob knows when to play `Yes sir.wav`. All names are in the lists below.
Capitals, commas, apostrophes and a number in front don't matter: `07 - yes, sir.wav` works too.

**Files with any other name** go into a subfolder:

| Folder             | When he plays it                                   |
|--------------------|----------------------------------------------------|
| Greetings          | He starts                                          |
| When you call him  | You say only "Bob"                                 |
| Doing a task       | He starts on something                             |
| Done               | It's done                                          |
| Did not understand | You should say it again                            |
| Did not work       | He can't do it or can't find it                    |
| Time is up         | A timer is over, or a reminder                     |
| Goodbye            | You quit him, say good night or shut down the PC   |
| Here it is         | He shows you an answer, like the time              |

With more than one file in a subfolder he switches between them. If a line has a file with its own name, that one is used.

## The sound files
- WAV, MP3 or FLAC, one file for each line. He cuts the silence at the start.
- M4A doesn't work, and many phones record in it. Open it in [Audacity](https://www.audacityteam.org) and export it as WAV.
- You can say something else than the line. His bubble still shows his own words.
- You don't need all 72. Start with [the ones you hear most](#yes-done). What has no file, he writes.
- Only use a voice you're allowed to use.

## He stays silent?
- Look at Voice in his window: it counts the lines that are ready.
- Say "Bob, talk again". That ends whisper mode.
- Check the volume on the same page and press Test. It plays his "Done."
- Some things he only writes, like switching tabs, because you see them anyway.

# All 72 lines

## Greetings
He says one of these when he starts. They take turns.

| File name                                | What to say                            | When he says it                        |
|------------------------------------------|----------------------------------------|----------------------------------------|
| You say I cook you eat.wav               | You say, I cook, you eat.              | Any time                               |
| Your Bob is ready for bobbing sir.wav    | Your Bob is ready for bobbing, sir.    | Any time                               |
| Bob is ready for baking sir.wav          | Bob is ready for baking, sir.          | 5 in the morning to 5 in the afternoon |
| What are you trying to do midday sir.wav | What are you trying to do midday, sir? | 11 to 2, around noon                   |
| I hope you had a good day sir.wav        | I hope you had a good day, sir.        | 5 to 10 in the evening                 |

## When you call only his name
You say "Bob", he picks one of these and listens.

| File name        | What to say    | When he says it     |
|------------------|----------------|---------------------|
| Yes.wav          | Yes?           | You said only "Bob" |
| Yes sir.wav      | Yes, sir?      | You said only "Bob" |
| Im listening.wav | I'm listening. | You said only "Bob" |

## Yes, done
The replies you hear most. He picks one from each group.

| File name               | What to say           | When he says it                |
|-------------------------|-----------------------|--------------------------------|
| Done.wav                | Done.                 | The job is done                |
| Got it.wav              | Got it.               | The job is done                |
| Thats done sir.wav      | That's done, sir.     | The job is done                |
| On it.wav               | On it.                | He is starting on it           |
| Sure.wav                | Sure.                 | He is starting on it           |
| Right away sir.wav      | Right away, sir.      | He is starting on it           |
| Playing it now.wav      | Playing it now.       | You asked for music or a video |
| Coming right up sir.wav | Coming right up, sir. | You asked for music or a video |

## Answers to what you ask

| File name                               | What to say                            | When he says it                                            |
|-----------------------------------------|----------------------------------------|------------------------------------------------------------|
| Here it is.wav                          | Here it is.                            | He shows the time, the date, a sum, your list or a picture |
| Yes the internet works.wav              | Yes, the internet works.               | "Is the internet working?" Yes                             |
| No there is no internet right now.wav   | No, there is no internet right now.    | "Is the internet working?" No                              |
| There is no text on the clipboard.wav   | There is no text on the clipboard.     | "Read the clipboard", but nothing is copied                |
| This is the top sir.wav                 | This is the top, sir.                  | "Go up" in a folder, but there is no higher one            |
| What do you want to ask.wav             | What do you want to ask?               | "Get Claude here": he waits for your question              |
| Its copied Paste it and press enter.wav | It's copied. Paste it and press enter. | Your question is copied for Claude                         |
| What volume would you like sir.wav      | What volume would you like, sir?       | You did not say how loud                                   |
| Sorry say that again.wav                | Sorry, say that again?                 | He did not understand you                                  |
| I didnt catch the numbers.wav           | I didn't catch the numbers.            | A sum without clear numbers                                |
| Its not possible for me sir.wav         | It's not possible for me, sir.         | A sum divided by zero                                      |

## Lists, timers and reminders

| File name                            | What to say                        | When he says it                                |
|--------------------------------------|------------------------------------|------------------------------------------------|
| Its on your list.wav                 | It's on your list.                 | Something is put on your list                  |
| Crossed off.wav                      | Crossed off.                       | Something is taken off it                      |
| Your list is clean sir.wav           | Your list is clean, sir.           | The whole list is cleared                      |
| Your list is empty sir.wav           | Your list is empty, sir.           | You ask for the list, it is empty              |
| That one is not on your list sir.wav | That one is not on your list, sir. | You cross off something that is not on it      |
| The timer is running.wav             | The timer is running.              | A timer is set                                 |
| Your time is up sir.wav              | Your time is up, sir.              | The timer is over                              |
| I will remind you sir.wav            | I will remind you, sir.            | A reminder is set                              |
| Sir a reminder.wav                   | Sir, a reminder.                   | It is time for a reminder. He shows your words |
| Nothing is waiting sir.wav           | Nothing is waiting, sir.           | No timer and no reminder is set                |
| Cancelled.wav                        | Cancelled.                         | A timer, a reminder or a shutdown is cancelled |
| I didnt catch the time sir.wav       | I didn't catch the time, sir.      | He did not understand the time                 |
| The stopwatch is running.wav         | The stopwatch is running.          | The stopwatch starts                           |
| The stopwatch is not running sir.wav | The stopwatch is not running, sir. | You ask for the stopwatch, it is off           |

## Notes, pictures, windows and videos

| File name                                                 | What to say                                               | When he says it                                     |
|-----------------------------------------------------------|-----------------------------------------------------------|-----------------------------------------------------|
| Noted.wav                                                 | Noted.                                                    | A note is written                                   |
| There are no notes yet.wav                                | There are no notes yet.                                   | You ask for notes, there are none                   |
| Forgotten.wav                                             | Forgotten.                                                | Your last note is deleted                           |
| Screenshot taken.wav                                      | Screenshot taken.                                         | A screenshot is taken                               |
| There is no screenshot yet.wav                            | There is no screenshot yet.                               | You ask for the last screenshot, there is none      |
| Google Lens is looking at it sir.wav                      | Google Lens is looking at it, sir.                        | "Search my screen"                                  |
| The folder is ready.wav                                   | The folder is ready.                                      | A new folder is made                                |
| That one is already there.wav                             | That one is already there.                                | That folder is there already                        |
| It can run something so I only show it You decide sir.wav | It can run something, so I only show it. You decide, sir. | The file could be a program, so he does not open it |
| Closed.wav                                                | Closed.                                                   | A window or program is closed                       |
| Stopped.wav                                               | Stopped.                                                  | The music or video is stopped                       |
| Picture in picture.wav                                    | Picture in picture.                                       | The video goes to a small window                    |
| Picture in picture off.wav                                | Picture in picture off.                                   | The small window is over                            |
| Moved.wav                                                 | Moved.                                                    | The small video is moved                            |
| The sound is back.wav                                     | The sound is back.                                        | The sound is on again                               |
| Alright.wav                                               | Alright.                                                  | You call off the question for Claude                |

## When it does not work

| File name                               | What to say                            | When he says it                              |
|-----------------------------------------|----------------------------------------|----------------------------------------------|
| That didnt work sorry.wav               | That didn't work, sorry.               | Something went wrong                         |
| This PC doesnt let me do that sir.wav   | This PC doesn't let me do that, sir.   | The PC does not allow it                     |
| I cant find that folder sir.wav         | I can't find that folder, sir.         | Folder not found                             |
| I cant find that file sir.wav           | I can't find that file, sir.           | File not found                               |
| I cant find that app sir.wav            | I can't find that app, sir.            | App not found                                |
| There is no window for that sir.wav     | There is no window for that, sir.      | No window to work with                       |
| I cant see that one open sir.wav        | I can't see that one open, sir.        | You want to close something that is not open |
| I cant close that one sir.wav           | I can't close that one, sir.           | It can not be closed                         |
| Nothing of mine is playing sir.wav      | Nothing of mine is playing, sir.       | No video of his is playing                   |
| Nothing is playing in the browser.wav   | Nothing is playing in the browser.     | Nothing plays in the browser                 |
| I dont have your games location yet.wav | I don't have your game's location yet. | He does not know where your game is          |

## Goodbye

| File name                                            | What to say                                         | When he says it                         |
|------------------------------------------------------|-----------------------------------------------------|-----------------------------------------|
| Goodbye sir.wav                                      | Goodbye, sir.                                       | "Quit Bob"                              |
| Good night sir.wav                                   | Good night, sir.                                    | "Good night, Bob"                       |
| In one minute sir Say cancel shutdown to stop it.wav | In one minute, sir. Say cancel shutdown to stop it. | The PC will shut down or restart        |
| Nothing was planned sir.wav                          | Nothing was planned, sir.                           | You cancel a shutdown, none was planned |
