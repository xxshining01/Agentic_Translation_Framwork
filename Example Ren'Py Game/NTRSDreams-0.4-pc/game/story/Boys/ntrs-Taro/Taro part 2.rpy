label Taro2:
    if _in_replay:
        show screen Replayexit
        "Confident?"
        menu:
            "Yes":
                $ confidence += 1

            "No":
                $ lenience += 2
        "Allow Kissing?"
        menu:
            "Yes":
                $ AllowKiss = True
            "No":
                $ AllowKiss = False
        "Had first kiss?"
        menu:
            "Yes":
                $ FirstKissHappened = True
            "No":
                $ FirstKissHappened = False
    scene black
    scene bg classroom day 
    show taro at left
    $ ex = "happytalkce"
    show kanade outfit ex at right
    with fade

    $ Taro = 2
    $ lewdness += 30
    $ lewdness_counter += 30

    k "Aaahhh, these empty rooms are so nice~"

    $ ex = "grince"

    "[k] sighs loudly as soon as we walk in."

    show taro htalk

    tar "Y-Yeah. They're pretty chilly compared to the others. "

    show taro

    $ ex = "happytalk"

    k "Right? Aah, I can just let loose in here."

    hide kanade
    hide taro
    show taro1 stretchclosed
    with dissolve
    $ ex = "grin"   

    play audio "Heartbeat.mp3"

    "She stretches her arms, showing off her midriff again."
    show taro1 stretch
    "Taro stares at her more intently this time, knowing he has permission to."

    hide taro1
    show kanade outfit ex at center

    $ ex = "smug"
    with dissolve

    "[k] smirks at me and gestures downward."

    "Hm?"

    "What does that mean?"

    "Then, with a little huff. . . "

    hide kanade
    show tar2 1
    with dissolve

    play audio "Heartbeat.mp3"

    "She bends forward all the way."

    "Flashing her whole ass to Taro behind her."

    tar "Wha- I. . . "

    k "Nnngh~ Mmh, haaa~"

    "She stretches and slightly bends her back little by little to show off more."

    k "One, two, three. . . "

    "After a couple seconds, she sighs."

    hide tar2
    show kanade outfit ex at center
    with dissolve

    $ ex = "happytalkce"

    k "Haaa~ So good."

    $ ex = "grin"

    "She stands upright and smiles."

    $ ex = "smugtalk"

    k "You like that?"

    $ ex = "smug"

    "Taro gulps loudly."

    tar "I-I. . .  Y-Yeah."

    $ ex = "grin"

    "She glances at me."

    if confidence >= 1:
        menu:
            "Give her a thumbs up.":
                m "That was great."
    elif lenience >= 2:
        m "Right. . . What he said."
    
    $ ex = "happytalk"

    k "Good! Then let's get started so you can have more!"

    stop music fadeout(5)

    $ ex = "grin"

    tar "Y-Yes! Please!"

    scene bg classroom day 
    show taro at left
    $ ex = "pensive"
    show kanade outfit ex at right
    with fade

    "Once the three of us take our seats, it's like everyone's studying switch flipped."

    "Again, Taro proves himself to be a really efficient tutor."

    "He manages to teach her in ways that just make more sense than our teacher's."

    $ ex = "sur"

    "Every time she gets something wrong, he teaches her an alternate method immediately."
    $ ex = "neutral"

    "Honestly, at this point, I'm going to start taking my own notes."

    "After about half an hour, we finish up our studying."

    $ ex = "pensive"

    "And then, Taro hands [k] the practice test."

    "The both of them look extremely nervous, for completely different reasons."

    m "You got this, [k]. Don't worry."

    "[k] takes my hand and squeezes it."

    $ ex = "talk"

    k "R-Right! Let's do it!!"

    $ ex = "pensive"

    

    scene bg classroom day 
    show taro at left
    $ ex = "sadbigsigh"
    show kanade outfit ex at right
    with fade
    "15 Minutes Later"
    k "Hawaaaaa. . .  Brain. Melting. Help."

    $ ex = "poutce"

    "She finished everything up pretty quickly."

    $ ex = "pout"

    "But that also means she over-exerted her thinking, so now she's lying on me for support."

    $ ex = "grince"

    "While Taro grades the test, I run my fingers through her hair and praise her."

    $ ex = "pensive"

    "After just a couple minutes, Taro puts his pen down and claps."

    show taro htalk

    tar "C-Congrats, [k]! You barely passed the mock exam!"

    show taro
    $ ex = "sur-talk"

    k "Huh?! For real?!"

    $ ex = "happytalkce"
    show kanade at pop

    "She shoots up from her chair and cheers."
    $ ex = "grin"
    show taro htalk

    tar "Well, granted, it's from last year's material, but you did better than last time!"

    $ ex = "happytalk"

    k "Nice~!"

    show kanade at pop
    $ ex = "grin"

    "She high fives Taro and sits back down."

    m "Good job, [k]!"

    $ ex = "happytalkce"

    k "Hehe~ Thank you~"

    $ ex = "happytalk"

    k "Haaa, feels good~"

    $ ex = "grin"
    show taro htalk

    tar "S-So. . .  Um. . . "

    show taro

    $ ex = "neutral"

    k "Hm?"

    $ ex = "happytalk"

    k "What's up? "

    $ ex = "grin"

    show taro talk

    tar "Um. . . "

    show taro

    if confidence >= 1:
        menu: 
            "The promise.":
                m "Your promise, [k]."

    elif lenience >= 2:

        $ ex = "pensive"
        k "Hmm??"
    
    $ ex = "happytalk"

    k "Ohhh~ Right, right, I forgot~"

    k "Well, I did promise~"

    $ ex = "smugtalk"

    k "But too bad I didn't do as well as I thought, so we can't go too far."

    $ ex = "happytalk"

    k "So how about this?"

    play music sex

    hide kanade
    hide taro
    show tar2 2-1
    with dissolve

    "[k] unbuttons her shirt and shows her cleavage off to Taro."

    show tar2 2-2

    k "Can you see it?"

    show tar2 2-1

    "Taro just looks shocked."

    show tar2 2-2

    k "Hello~?"

    show tar2 2-1

    tar "U-Um, uh, yeah. . . "

    show tar2 2-2

    k "Oh, c'mon. This is barely anything. I'm not even showing much."

    show tar2 2-3

    "She tugs at her shirt some more to expose more of herself."

    "Taro's face is entirely red now."

    show tar2 2-2

    k "You really don't have much experience, huh? Do you even have any cute girls in your class?"

    show tar2 2-1

    tar "N-Not really. Definitely not as cute as you. . . . ."

    show tar2 2-2

    k "Aww, how sweet~"

    k "You really have a way with words, Taro~"

    hide tar2 with dissolve

    "With that, [k] giggled and started unbuttoning her top."

    k "I'll show you a little more~"

    k "Hmmm~ hmm~"

    "My girlfriend stands up and sits down on my table, crossing her legs right in front of us."

    "She moves delicately, unbuttoning her shirt one at a time."

    "I can see she's blushing ever so slightly."

    "She's feeling a bit embarrassed. "

    "Regardless, she keeps a smile on her face on continues on."

    "Until her top is fully open."

    show tar2 3-1 with dissolve

    "Then, she takes it off."

    tar "Hwah-!"

    show tar2 3-2

    k "Whew~! This feels great!"

    show tar2 3-1

    "Her modest breasts bounce slightly as she stretches again."

    "Not too big, not too small. . . "

    "It's. . .  really hot how her skin contrasts with her black bra."

    show tar2 3-2

    k "Do you like {i}this{/i} Taro?"

    show tar2 3-1

    "He's flabbergasted."

    "He brings his legs close together."

    show tar2 3-2

    k "Oh~? You pop a boner?"

    show tar2 3-1

    tar "W-Wha?! "

    "He hands his head quietly, but then nods."

    tar "Y-Yeah. . .  "

    show tar2 3-2

    k "Hehe~ That's pretty hot, Taro."

    k "As usual you act so much differently from the guys in my class."

    k "Hey, c'mon, it's fine! Take a good look!"

    show tar2 3-1

    "Taro slowly lifts his head and looks intently at her chest."

    "He comes really close, almost like he was gonna rip her bra off and suck her tits."

    ". . . Calm down, stupid. Taro's too timid to do something like that."

    "But seriously. . .  Seeing my girlfriend expose herself to someone else like this is. . .  insanely hot."

    "Especially since I'm so close to her."

    "I notice that her breathing is getting a little rough."

    "Drops of sweat drip down her neck, and she's shaking a little bit; either out of nervousness or lust."


    menu: 
        "{color=#1659f5}Put a hand on her thigh":                
            $ lewdness += 10
            $ lewdness_counter += 10

            "I put a hand on her thigh to reassure her."

            show tar2 3-3
                
            "She yelps and jumps a bit, but when she looks at me, she smiles gratefully."

            "She's. . .  very warm."

            show tar2 3-4

            "Her skin is so soft and beautiful."

            "I'm tempted to kiss her, but I'll hold back for now."

        "Let her do her thing.":
            "I don't want to get in her way. . . This is good enough for me."
    
    show tar2 3-2

    k "S-So? Do you just wanna look?"

    play audio "Heartbeat.mp3"

    k "Or do you want to touch them?"

    show tar2 3-1

    tar "Huh?! Is that okay?!"

    show tar2 3-4

    k "Is it, [m]?"

    if confidence >= 1:
        menu:
            "Go ahead":
                m "As long as you're okay with it, [k]."
    elif lenience >= 2:
        m "Y-Yeah. Go ahead."
    
    show tar2 3-2

    k "You heard him~"

    k "So? What do you say?"

    show tar2 3-1

    tar "I-If it's really okay then. . .  I do."

    show tar2 3-4 

    "She grins and puffs her chest out."

    "Taro awkwardly stands up and comes around behind [k]."

    "Then. . . "

    show tar2 4-3 with dissolve

    "He gently gropes her tits."

    k "Nngh. . . "

    k "Mmh, haa. . . "

    tar "M-Man. . . "

    tar "T-This is. . .  This is crazy."

    show tar2 4-2

    k "Mmh~ H-How are they, Taro?"

    show tar2 4-1

    tar "R-Really soft. . .  "

    tar "Much softer than I'd ever thought. . . "

    show tar2 4-4

    "His fingers dig into her soft skin, one digit at a time, basking in the moment."

    show tar2 4-5

    k "Mmh, haa, haaa~"

    show tar2 4-4

    "She's. . . enjoying this."

    "Taro hunches over a bit as he leans against her. He continues rubbing over her bra, pushing her closer to him."

    play audio "Heartbeat.mp3"

    show tar2 4-7

    "The way her bra digs into her skin, the way she accepts Taro's touch and leans into him, the way she moans and gasps under his touch. . ."

    "It'll drive me crazy."

    show tar2 4-6

    k "H-Hey, Taro~"

    show tar2 4-7

    tar "S-Sorry, I just. . ."

    show tar2 4-5

    k "N-Nnh, haa, haaa, this feels. . ."

    show tar2 4-6

    k "Mmh~ Really good~"

    show tar2 4-7

    tar "D-Does it? I'm not pushing too hard on you?"

    show tar2 4-2

    k "Not at all~"

    k "Mmh~ In fact, you can grope me more, y'know. C'mon~"

    show tar2 4-3

    "Taro purses his lips as he moves a little quicker."

    show tar2 4-4

    k "Mmh, hnngh, haaa. . . "

    show tar2 4-6

    k "Y-You're pretty, mmh, good, Taro~"

    show tar2 4-4

    tar "A-Am I?"

    show tar2 4-6

    k "Mmh, haa, haaa, nnh. . ."

    k "Y-Yeah. Mmmh, you're being really, nh, gentle."

    show tar2 4-4

    tar "Well you know this is my first time doing something like this. . . !"

    show tar2 4-6

    k "Which means you can get even better in the future, huh~"

    show tar2 4-5

    k "Mmh, haa~"

    k "Haa. . .  T-The way you're touching me is. . .  mmh. . . "

    show tar2 4-6

    play audio "Heartbeat.mp3"

    k "[m]~ It's turning me on more than I thought~"

    show tar2 4-4

    "My dick twitches."

    menu:
        "{color=#1659f5}Kiss her cheek":
            $ lewdness += 10
            $ lewdness_counter += 10
            "I kiss her cheek."

            show tar2 4-8

            k "Nngh!!"

            "[k] shivers and pants heavily."

        "Let her keep enjoying it":
            
            show tar2 4-5

            k "Mmh, haa, haa~"
            
            tar "T-This is amazing, [k]. . . "

            tar "Y-You really are beautiful. . . "

            show tar2 4-8

            k "Mmh~!"

            "[k] shivers and pants heavily."

    show tar2 4-7

    tar "W-What happened?! Are you okay?"

    hide tar2 with dissolve

    "He immediately lets go and backs away."

    $ ex = "horniom"
    $ outfit = "skirtbra"

    show kanade outfit ex at center with dissolve

    k "Haa, haaa, haaa. . . ."

    "I just nod my head at him."

    m "Was that good, [k]?"

    $ ex = "hornihtalk"

    k "Haa, haa. . .  Y-Yeah~"

    k "You just made me cum, Taro~ Just by touching my tits."

    $ ex = "horngrin"

    tar "A-Are you serious?! I-I did that?!"

    $ ex = "hornihtalk"

    k "Y-Yup~ You really are pretty good."

    $ ex = "horni"

    k "Mmh. . . "

    "It takes her a couple minutes to catch her breath before she returns to normal."

    $ ex = "hornycetalk"

    k "Haaa. . .  "

    $ ex = "neutral"

    tar "U-Um. . .  I suppose I'll leave for now."

    $ ex = "hornihtalk"

    play audio "Heartbeat.mp3"

    k "Hmm? You don't wanna do more?"

    $ ex = "horngrin"

    "Her voice is teasing, but she's seriously asking."

    "Taro and I gulp."

    tar "U-Um. . .  No. . .  Honestly I. . .  I came as well. . . "

    $ ex = "happytalk"

    k "Oh! I see."

    $ ex = "happytalkce"

    k "Let's have more fun next time, then~"

    $ ex = "grin"

    tar "Y-Yes! Thank you!!"

    "Taro leaves with an awkward walk."

    $ ex = "kiss"

    "[k] leans against me and kisses my cheek."

    $ ex = "horniom"

    k "H-How was that, [m]?"

    $ ex = "horngrin"

    m "You really are the best."

    $ ex = "grince"

    "I hug her tightly."

    m "Is he really that good?"

    $ ex = "happytalk"

    k "Yeah. . .  He'll be able to turn on any girl if he gets more experience."

    $ ex = "smugtalk"

    k ". . . Speaking of."

    $ ex = "smug"

    "She turns around and grabs my hand."

    $ ex = "hornihtalk"

    k "I'm horny. Fuck me."

    stop music fadeout(5)

    $ ex = "horni"

    "After that, the two of us quickly had sex, then left the school for the afternoon."

    "+[lewdness_counter] Lewdness"

    $ renpy.end_replay()

    $ lewdness_counter = 0
    $ outfit = "school"
    jump decidenextday
