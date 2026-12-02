label Second_Maid_Job:

    $ SecondMaidJob = True
    $ FirstMaidJob = False

    if _in_replay:
        show screen Replayexit

    scene bg maidcafe with fade

    play music sex3

    ## What kind of CGS here?

    ## Kanade letting a customer grope her. Maybe even sitting next to him. pretty much the cgs i already made for the previously first edition of the maid event

    ## And then a silhouette of a maid getting bahoonga'd in the VIP room LMFAO??????????

    if overworld_together:

        "I decided to go with [k] and check out what's going on with her job."

    else:

        "I decided to go visit [k] and see what's going on with her job."

    "Right now, I'm sitting in the corner of the cafe, as per the usual."

    "All the maids look pretty cute, and, as usual, all the guys completely gawk at them."

    "A couple of the girls wink at me, sometimes even giggling to each other as they pass by."

    "I uh..."

    "They must know [k] and I are dating."

    "But man thinking about it there are a pretty diverse amount of guys."

    "We have the usual otakus, both gross looking but also normal, we've got some tired old businessmen, some guys from other schools..."

    "And they're all here to be waited on by cute maids."

    show maidjob2 1-1 with dissolve

    "And in the case of my girlfriend... a sexy maid."

    "She looks insanely cute in it."

    "So cute that it's driving me nuts."

    "She only had the one day of work, but she already looks so much more confident."

    "She casually takes the orders of the guys around her."

    "Yuuko is right behind her, admiring the work she's done."

    hide maidjob2 
    $ noutfit = "maid"
    $ nex = "grin"
    show nkanade noutfit nex at center
    with dissolve

    "Soon enough, [k] finally walks up to me."

    $ nex = "happytalk"

    k "Welcome, Master~! How may I serve you today?"

    $ nex = "grin"

    m "...Hi. I'll just take a coffee today."

    $ nex = "smugtalk"

    k "Juuust a coffee?"

    $ nex = "smug"

    "She grins and bends down a bit. There's a gleaming silver pin hanging on her apron"

    "I see... She has the pin on."

    hide nkanade
    show maidjob2 2-1 
    with dissolve

    "It's... hard to even look up though when her perfect legs are so distracting."

    "But the pin..."

    "Which means..."

    if confidence >= 1:

        menu:

            "Touch her.":
                
                show maidjob2 2-2 
                with dissolve

                "I gulp. And then quietly... ever so slowly... I reach out and carress the back of her thigh."

                k "Nnh-!"

                "Fuck she's so soft..."

                m "You feel great."

                $ nex = "happytalk"

                k "Nh... hehe. That's all you have to say?"

                $ nex = "grin"

                "Despite her words, she still blushes."

                "My hand unconsciously squeezes just a bit tighter."
                hide maidjob2
                $ nex = "sur-mo"
                show nkanade noutfit nex at center 
                with dissolve

                

                k "Eep-!"

                $ nex = "sur"

                "Her blush deepens, and she brushes me away lightly."

                "Fuck."

                "Cute."

                $ nex = "happytalk"

                k "A-Anyways~ I'll get that coffee out for you soon, Master!"

                $ nex = "grin"

            "Don't touch her.":

                m "Y-Yeah. That's it."

                $ nex = "happytalk"

                k "Aww, boo. But sure! I'll get that coffee out for you soon, Master!"

                $ nex = "grin"
        
    elif lenience >= 2:

        m "Y-Yeah. That's it."

        $ nex = "happytalk"

        k "Aww, boo. But sure! I'll get that coffee out for you soon, Master!"

        $ nex = "grin"

    "[k] walks away with a slight sway in her hips."

    "She smiles at other customers as she walks, and returns to the kitchen."

    # Fade out fade in

    scene bg maidcafe
    show nkanade noutfit nex at center
    with fade

    "[k] comes back around and drops off my coffee at my table."

    $ nex = "happytalk"

    k "Alright, ready?"

    $ nex = "grin"

    show maidjob2 3-1 with dissolve

    "She leans down a bit... and shows off some of her cleavage."

    show maidjob2 3-2

    "Then she proceeds to blow on it just a bit."

    show maidjob2 3-1

    k "Phoo.... There. Should be safe to drink now Master."

    k "Special service on the house~"

    show maidjob2 3-3
    $ renpy.pause (0.3)
    show maidjob2 3-4
    $ renpy.pause (0.3)
    show maidjob2 3-3
    "She winks at me."

    hide nkanade
    hide maidjob2 with dissolve

    "Then she spins around and turns away."

    "God she's beautiful."

    show maidjob2 1-1 with dissolve

    "[k] steps away and continues serving the customers around her."

    "Her skirt ocassionally flips, giving us a glimpse at her perfect thighs and the round of her ass."

    "And it's the fact that it doesn't bother her that's enticing."

    "She just looks incredibly cute while being a bit of a tease."

    "Another customer calls her over."

    hide maidjob2 with dissolve

    "That spot's... kind of weird."

    "It's in a bit of a tucked away bit of the cafe, with some dividers around."

    "Wonder what that is."

    "She walks over to him with that usual smile on her face."

    "But then he says something..."

    "And her face burns bright red."

    "She nods bashfully..."

    show maidjob2 4-1 with dissolve

    "And then proceeds to sit next to him."

    show maidjob2 4-3

    k "So how may I serve you today, Master?"

    show maidjob2 4-1

    "Man" "Mm. You're cute."

    show maidjob2 4-3

    k "Thank you very much Master!"

    k "Is there anything in particular you're interested in today?"

    show maidjob2 4-2

    "Man" "Mhm. I'll take a small slice of cheesecake, please."

    show maidjob2 4-3

    k "Small cheesecake, got it."

    show maidjob2 4-2

    "She writes on her notepad easily."

    "Man" "And that."

    show maidjob2 4-4

    "He points at her pin."

    "Man" "I'll enjoy that, too."

    play audio "Heartbeat.mp3"

    show maidjob2 4-3

    k "O-Oh? D-Do I interest you Master?"

    show maidjob2 4-2

    "Man" "That's right. You're new, so I figured you might need a bit of a refresher."

    "Man" "But that'll wait. I'm hungry."

    show maidjob2 4-3

    k "R-Right! Well then, I'll return soon Master~"

    hide maidjob2

    $ nex = "neutral"
    show nkanade noutfit nex at center 
    with dissolve

    "She gets up and holds the notepad close to her chest."

    hide nkanade with moveoutleft

    "She takes a few quick breaths before skipping off to the kitchen with a burning red face."

    "Fuck. Why the fuck is she so cute."

    "And what the hell was all that?"

    "Why is she so embarrassed?"

    "But it's... different... And I love seeing that."

    "And apparently other guys, too, as I see them looking at her with even more interest than before, if that's possible."

    show nkanade noutfit nex at center with moveinleft

    "[k] comes back after a few minutes with the cheesecake."

    "She sets it down gently, a schooled expression back on her face."

    "But after putting it down..."

    "Man" "What's your name again, miss?"

    $ nex = "happytalk"

    k "O-Oh! My name's [k]."

    $ nex = "grin"

    "Man" "[k]. Pretty name."

    "Man" "Do me a favor and put your hands on the table, [k]."

    $ nex = "happytalk"

    k "...Okay, Master."

    hide nkanade with dissolve

    "Her face is bright red again."

    show maidjob2 5-1 with dissolve

    "She puts her hand on the table."

    "Because of that her posture shifts. She leans in, making her chest and cleavage more prominent."

    "And from behind... the skirt rides up a bit to show off her long legs."

    show maidjob2 5-2

    "Random Man" "Bro..."

    "Rnadom Man 2" "Dude, I know... Thank fuck she's got a pin..."

    "This is what it means...?"

    "But surely this-"

    show maidjob2 6-1 with dissolve

    k "Mmfh~!"

    play audio "Heartbeat.mp3"

    "The man casually lifts his hand and carresses her ass."

    show maidjob2 6-2

    k "M-Master, please give me a warning before you do that."

    show maidjob2 6-3

    "Man" "But you're my maid now, so I can do what I want."

    "Man" "Mm... The curve is perfect. And your skin's incredibly soft and smooth."

    "Man" "And this complexion... You must be living a \"healthy\" life, huh?"

    show maidjob2 6-2

    k "Nnh-! I-I suppose you can, mmh, say something like that."

    show maidjob2 6-4

    "Her smile is awkward, but it isn't forced."

    "[k] tries her best to keep her professionalism in place, but the way the man's hand trails down to her thighs makes her squirm."

    show maidjob2 6-2

    k "Mm... I-I take it you're a regular customer, Master?"

    show maidjob2 6-4

    "Man" "That's right. I've had my fair share of some of the finest girls around here."

    "Man" "And you [k] are already one of the best."

    "Man" "This is a fine ass you have here."

    show maidjob2 6-6

    k "Mmh-!"

    "She leans against the table more, her blush coursing all over her skin."

    "She even tries to step away a bit to catch her breath. But the man's hands are incessant."

    "She'd normally tell him off if she really wasn't feeling it..."

    "But this is work."

    "And that pin means her consent."

    show maidjob2 6-5

    k "T-Thank you, Master~"

    k "I'm glad I, nnh-! I'm glad I'm to your liking~"

    show maidjob2 6-6

    play audio "Heartbeat.mp3"

    "Man" "Loosen up a bit, girl. You can't be embarrassed like this later down the line."

    k "H-Hmm?"

    "Man" "Bah nevermind."

    "Man" "I expected you to be a bit more spunky, but seeing you flustered like this is quite a treat in itself."

    ".....It really is."

    "Man" "I've had my fill."

    "Man" "Thank you for the meal."

    hide maidjob2 

    $ nex = "neutral"
    show nkanade noutfit nex at center
    with dissolve

    "He says as he finally lets her go starts eating his cheesecake."

    "[k] bows lightly, a flustered smile on her face."

    $ nex = "talk"

    k "E-Enjoy, Master~"

    $ nex = "pensive"

    hide nkanade with dissolve

    "She hurries away. Not out of anger or fear. Just pure embarrassment."

    "...I just got turned on by seeing my cute girlfriend get harrassed."

    "And fuck was it hot."

    scene bg maidcafe 
    show nkanade noutfit nex at center
    $ nex = "neutral"
    with fade

    "After a while, [k] drops by my table and hands me my check."

    "She has a cute awkward smile on her face."

    $ nex = "happytalk"

    k "Did you like your coffee master?"

    $ nex = "neutral"

    "Her voice is soft, yet sweet."

    $ nex = "happytalk"

    k "A-And, uh... maybe the view too?"

    $ nex = "neutral"

    play audio "Heartbeat.mp3"

    m ".....Yeah. I did."

    "I take a few breaths to calm down. And mainly to try to get my boner to go away."

    "I finish paying for my food and write my signature on the receipt."

    "I stand awkwardly."

    "[k] is still there, next to me, shifting cutely side to side."

    m "I guess I'll... see you later?"

    $ nex = "happytalk"

    k "Y-Yeah. See ya. Lo-{nw}"

    $ nex = "sur-mo"
    
    extend " Oops!"

    $ nex = "grin"

    "She bows lightly."

    $ nex = "happytalk"

    k "See ya, Master~"

    $ nex = "grin"

    "The door shuts behind me."

    ### Scene change
    scene bg maidcafe
    show maidjob1 2-1 
    with fade

    "After [m] leaves, it's time for [k]'s break."

    "She crashes on the stiff couch and wipes her face."
    
    show maidjob1 2-2

    k "Phew....."
    
    show maidjob1 2-1
    
    "This really isn't like her."

    "She's usually so confident and cool, and she makes sure to tease everyone."

    "But it just didn't come to her."

    "The way that man easily handled her and touched her."

    "Not to mention the other guys watching her with a hungry gaze."

    "It turned her on, yes... but it was so different than normal."

    "She felt so... powerless, even if she wasn't."

    "This being a job just makes things so different."

    "Especially since [m] was there."

    "She couldn't have done the usual and tease him."

    "In a way, she was \"cucked\" as well."

    "But she can't deny it was a little nice."

    "Being in a position where she has no \"choice\" but to accept."

    "It's just... an incredibly different experience for her."

    show maidjob1 2-2

    k "Haaa..."

    k "This job sucks."

    show maidjob1 2-1

    "Yuuko" "Already too much for you?"

    hide maidjob1

    show nkanade noutfit nex at right
    show maid neutral at left

    $ nex = "sur"
    with dissolve

    "[k] jolts up."

    "Yuuko had entered in silence. But she doesn't look mad."

    "Rather, she has a grin on her face."

    $ nex = "talk"

    k "S-Sorry. I didn't mean it like that."

    $ nex = "pensive"

    show maid talk 

    "Yuuko" "Oh? How do you mean then."
    
    show maid neutral
    $ nex = "talk"

    k "It's just... y'know..."

    $ nex = "pensive"
    show maid talk

    "Yuuko" "Nope. You gotta let me know."

    show maid neutral
    $ nex = "talk"

    k "It's..."

    k "I get..."

    $ nex = "sadbigsigh"

    k "Haah... If things are like that all the time then..."

    $ nex = "talk"

    k "I'm gonna be horny every day."

    k "And I won't be able to do anything about it."

    $ nex = "pout"

    "[k] pouts adorably and looks away."

    "How humiliating."

    "This is like the third day she's talked with Yuuko, and she's already complaining that she won't be able to get herself off."

    "And contrary to expectations again, Yuuko doesn't comment on it."

    "Instead..."

    show maid htalk

    "Yuuko" "[k], come with me real quick."

    $ nex = "neutral"
    show maid neutral

    k "Hmm?"

    "[k] fixes herself up a tiny bit before stepping out of the break room, following after Yuuko."

    "Instead of going to the right where the main floor is, they go the opposite direction."

    "Deeper into the maid cafe, where she wasn't exactly allowed to visit before."

    $ nex = "talk"

    k "Where uh... Where we goin'?"

    $ nex = "pensive"

    show maid htalk

    "Yuuko" "Gonna show you just exactly what this pin gives you."

    show maid smugtalk

    "Yuuko" "And... well. A little solution to your problem~"

    show maid smug

    $ nex = "sur"

    "[k]'s eyes widen."

    "The girls continue walking down a suspiciously longer hallway than the size of the building could have."

    "There are lines of doors in the dark red hallway, leading to individual rooms."

    $ nex = "pensive"

    "Yuuko walks up to a door and knocks on it."

    show maid htalk

    "Yuuko" "I'm here, Master."

    show maid neutral

    "???" "Come in."

    "Yuuko opens the door. [k]'s heart races."

    "The two girls step in."

    scene bg sexroom with fade

    "The room is built just like a love hotel."

    show maidjob2 7 with dissolve

    "The rotund man on the large queen size bed is mostly naked, save for the towel wrapped around his waist."

    hide maidjob2 

    $ nex = "sur"
    show nkanade noutfit nex at right 
    show maid smug
    with dissolve

    "[k] blinks a couple times to understand what the hell is going on."

    "She glances at Yuuko."

    "Her senpai simply smiles at her."

    show maid smugtalk

    "Yuuko" "Master, this is one of our newest girls."

    "Yuuko" "I hope you don't mind if she watches~"

    show maid smug

    "The man leans forward, his folds compressing under him."

    "???" "Well, I don't mind at all."

    "???" "But hurry, Yuuko. I paid good money for this."

    show maid smugtalk

    "Yuuko" "As you wish Master Shinji."

    show maid smug

    "Yuuko bows gently and walks towards the man."

    "A wide smirk is on his lips as Yuuko puts in a little sway in her hips."

    "[k] gulps. She hasn't seen another girl do this before."

    "It's... kind of turning her on."

    show maidjob2 8-1 with dissolve

    "[k] watches Yuuko move casually and sits next to Shinji on the lush bed. Then, Shinji removes the towel."

    "Frankly, it's pretty small. It doesn't make her gulp in awe like other guys, but somehow..."

    "This situation turns her on."

    show maidjob2 8-3 with dissolve

    "Her gorgeous senpai nonchalantly takes Shinji's less than average member..."
    
    "Then starts to jack him off slowly."

    "The man shows no shame, and just admires her touch."

    "[k] would usually think girls would get turned off by such a smaller dick."

    "But Yuuko... she looks genuinely turned on. Even beyond the fact that this is her job."

    "No, maybe it's because it's her job."

    "And for some reason... that gets [k] a little wet."

    show maidjob2 8-2

    "Shinji" "Aah... Fuck. Your hand is perfect, Yuuko."

    show maidjob2 8-4

    "Yuuko" "Mmm, thank you master ♡"

    show maidjob2 8-3

    "[k] instinctively squeezes her legs."

    "Yuuko is jacking a \"master\" off for work."

    "That's what the pin means."

    "And this pin..."

    "She can get [m] to watch somehow."

    "And just thinking about it."

    "[k] feels herself reaching to touch herself, but she refuses."

    "Not now. Not yet. Not until [m] knows so she can tease him."

    show maidjob2 8-4

    "Yuuko" "H-How is it Master? Am I doing good?"

    show maidjob2 8-3

    "Shinji" "Nnh... Perfect, my dear."

    "Shinji" "This is why you're my favorite every time I come here."

    show maidjob2 8-5

    "Yuuko" "Mm~ Master~"

    show maidjob2 8-6 with dissolve

    "Yuuko kisses him while jacking him off."

    "Shinji groans at her seemingly more than professional kiss."

    "And Yuuko herself...?"

    "[k] imagines this must be the face she makes when she makes out with [m]."

    show maidjob2 8-7 with coom

    "In that instant, he ejaculates."

    "There isn't a shred of shame on his face."

    show maidjob2 8-8 with dissolve

    "Yuuko lifts her hand, scoops up all of his cum, and swallows it."

    "Yuuko" "Nnh~"

    "Shinji" "Haah. Perfect. Give me a few minutes, and we'll continue."

    hide maidjob2 
    show nkanade noutfit nex at right
    show maid smug at left
    with dissolve

    "He gets up from the bed and heads to the bathroom."

    "[k] gulps and looks at Yuuko, who's still lapping up his cum."

    $ nex = "talk"

    k "U-Umm..."

    $ nex = "neutral"

    show maid htalk

    "Yuuko" "Mmf... O-Oh, [k]. R-Right. Sorry."

    show maid neutral

    "She gets up and gets some hand sanitizer on the side of the bedside table."

    "She looks flushed and awkward, but seems proud about what she just did."

    show maid htalk

    "Yuuko" "So yeah. If getting hot and bothered and not being able to do anything about it is the problem..."

    show maid smugtalk

    "Yuuko" "Then you always have this option~"

    show maid smug

    "[k]'s pussy throbs."

    $ nex = "talk"

    k "D-Does it, um... Go further?"

    $ nex = "pensive"

    "Yuuko glances back towards the bathroom. Then she grins."

    show maid smugtalk

    "Yuuko" "Of course it does."

    show maid smug

    "[k]'s breath grows heavier."

    $ nex = "talk"

    k "Y-Yeah, that might uhh..."

    $ nex = "pensive"

    show maid htalk

    "Yuuko" "And don't worry. We won't tell your boyfriend. This is just a job after all."

    show maid neutral

    $ nex = "neutral"

    "[k] smiles awkwardly. She could read between the lines there."

    "But inside, a grin deepens."

    "This could be fun either way."

    "Let him know and get him on board, or maybe even pretend she really is \"going behind his back\"."

    "She taps her chin playfully."

    $ nex = "happytalk"

    k "R-Right. Well... I won't stick around then. Gonna finish up my shift."

    $ nex = "neutral"

    show maid htalk

    "Yuuko" "Oh for sure. I'll be here for a while~"

    show maid neutral

    "[k] fans her face, nodding. She steps outside and shuts the door gently behind her."

    scene bg maidcafe with fade

    "The next few hours are agonizingly slow."

    "There's only one thought in her mind:"

    "How should she tell [m]? And more importantly... how does she make it fun for the both of them?"

    "She feels like this will be a secret... for now."

    "She'll tell him more when she feels it's right."

    "But that'll have to wait. She already got his permission to do other stuff."

    "And right now she needs dick. Specifically [m]'s."

    stop music fadeout 3

    "That night, she came just a bit more than normal."

    $ renpy.end_replay()

    jump daycycle

    
    
