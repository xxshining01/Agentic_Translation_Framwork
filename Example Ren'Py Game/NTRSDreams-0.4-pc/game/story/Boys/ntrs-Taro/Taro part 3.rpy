label Taro3:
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
    show tar3 1-1
    with fade

    $ Taro = 3

    $ lewdness += 30
    $ lewdness_counter += 30

    "Today, [k] immediately went to her seat and sat down."

    show tar3 1-2

    k "C'mon guys~ Let's hurry and finish!"

    show tar3 1-1

    "Taro and I look at each other anxiously."

    "She's rushing us because she wants to have fun with Taro. . . "

    "Man. . . "

    "The two of us start walking towards the desk when I realize something."

    "She's sitting where I usually sit."

    "[k] looks at Taro and taps the seat next to her."

    show tar3 1-3

    "Then she gives me a sneaky look."
    
    stop music fadeout(5)

    "I see."

    "She's going to take action."

    "Taro awkwardly makes his way over and sits down next to her."

    "As he sits down. . . "

    show tar3 2-1 with fastdissolve

    play music sex

    "She immediately takes her top off."

    "My girlfriend is sitting next to another guy, showing off her bra. . . "

    show tar3 3-1 with fastdissolve

    k "Okay, Taro~ What're we doing today?"

    show tar3 3-2

    "Taro stares at [k]'s tits for a few seconds before snapping out of it."

    tar "R-Right, so today, let's focus on history. . . "

    show tar3 3-1

    k "Really? History?"

    k "Hey, I have an idea. Why don't we try something else?"

    show tar3 3-2

    tar "S-Sorry?"

    show tar3 3-4

    k "Y'know~"

    play audio "Heartbeat.mp3"

    show tar3 3-3

    "She grins and takes his hand."

    tar "Bwuh-!"
    
    show tar3 3-4

    k "Sex ed~"

    k "A practical lesson, of course~"
    $ ex = "horngrin"
    $ outfit = "skirtbra"
    hide tar3
    
    show kanade outfit ex at center
    with dissolve

    "She giggles as she takes him by the hand and stands up."

    "She takes him to the teacher's desk and smiles."

    $ ex = "hornihtalk"

    k "So? What do you say?"

    k "Do you want to touch me?"

    $ ex = "horngrin"

    tar "H-Huh. . . ?"

    $ ex = "hornihtalk"

    k "I'm asking if you want to. "

    $ ex = "horngrin"

    tar "Um. . .  Y-Yes. If it's okay. . . "

    "She looks at me."

    $ ex = "hornihtalk"

    k "What about you, [m]?"

    $ ex = "horngrin"

## add kissy dialogue here
    $ rngnumber = renpy.random.randint(1, 2)
    if AllowKiss and confidence >= 1:
        menu:
            "{color=#1659f5}Actually. . . (Kiss)":
                jump TaroFirstKiss
            "It's okay.":
                m "It's okay."
    #Add [k] choice to kiss here? Can deny it to increase confidence or not. 
    elif rngnumber == 2 and AllowKiss and lenience >= 2:
        m "It's okay with me. . ."
        
        "Suddenly, her eyes light up, and she shoots me a glance."

        $ ex = "hornihtalk"

        k "Actually~"

        jump TaroFirstKissKanade

    elif confidence >= 1:
        menu: 
            "It's okay.": 
                m "It's okay."
    elif rngnumber == 1 and lenience >= 2:
        m "Y-Yeah, it's fine. . ."

    $ ex = "hornihtalk"


    k "Hehe~ Thanks."
    
    hide kanade
    hide tar3 
    with dissolve
    
    k "Okay~"
    label tarofirstkissevent1:
    show tar3 8-2 with dissolve

    play audio "Heartbeat.mp3"

    "[k] leans back against the desk, lifting her legs up to expose her panties."

    tar "U-Um. . ."

    show tar3 8-1

    k "What do you think, Taro?"

    show tar3 8-2

    "She takes his hand and guides it to her lower area."

    "Taro's eyes widen as he realizes where she's going."

    show tar3 8-1

    k "T-This also has to be a first for you, right?"

    k "Touching a girl's pussy~♡"

    show tar3 8-2

    play audio "Heartbeat.mp3"

    "Taro's gulp is loud enough for me to hear."

    "Or was that my own?"

    "Hearing her talk like that to another guy can drive me insane."

    "Soon, she places hes hand right over her panties."

    "[k] winces a bit as he touches her, but she smiles and leans back against the desk."

    tar "W-Whoa. . . "

    "[k] grins at him."

    show tar3 8-1

    k "W-What is it?"

    show tar3 8-2

    tar "Your panties are sticky. . . "

    show tar3 8-1

    k "Well, duh, I'm wet♡"

    k "So? Why don't you touch me down there?"

    k "Why don't you finger me, Taro♡?"

    show tar3 8-2

    "He gulps again."

    tar "O-Okay. . .  I will. . . "

    show tar3 5-1 with dissolve

    "My heart races as he lifts her skirt, nervously moving his fingers down towards her panties."

    show tar3 5-2

    "Slowly, his fingers rest at the entrance to her panties."

    show tar3 5-3

    tar "I-I'll do it, [k]."

    show tar3 5-5 

    k "Mmh, haa, g-go ahead♡"

    show tar3 5-3

    "Even those small acts have turned her on more."

    "Taro nods and finally puts his fingers in her panties."

    "He moves slowly, as if he's still hesitant to even touch her."

    show tar3 5-7

    "[k] sneaks excited glances at me, making sure I'm watching her. . ."

    show tar3 5-3

    "She moves her body slightly. Her back curved, and she leaned into Taro's touch. I nearly came."

    tar "O-Oh my god. . . "

    show tar3 5-5

    k "Mmh, haa, h-how does it feel~?"

    show tar3 5-1

    tar "S-So hot. Just the area in front is steaming. . . "
    show tar3 5-5

    k "That's just how I am~♡"

    show tar3 5-6

    k "Ah, and also 'cus my boyfriend's watching me~♡♡♡"

    show tar3 5-8

    "She grins and winks at me."

    "Taro bites his lip as he finally pushes his fingers in."

    show tar3 5-4

    k "Hnngh, mmh, haa, haaa♡♡♡"

    "[k]'s face scrunches as his fingers enter inside her."

    show tar3 5-3

    k "J-Jeez. . .  haa, haaa♡"

    k "Your fingers are so long, Taro~"

    show tar3 5-4

    k "Nnh, haa, haa, y-you're pretty deep inside, mmh♡"

    "Taro, almost in a trance, is solely focused on her pussy."

    "He then slowly starts moving, pushing his fingers in and out."
    play sound "wet.ogg" loop

    show tar3 5-10

    k "Hyaa~ Aah, aahn, mmh, nnh~♡"

    play audio "Heartbeat.mp3"

    k "Haaa, s-shit, this is, this is really nice♡♡♡"

    show tar3 5-9

    "I can hear the sound of her pussy from here."

    "My dick's hard as shit right now."

    "Watching my girlfriend weak in the knees from another guy fingering her."

    "Taro grits his teeth as he awkwardly tries to go faster."

    show tar3 5-5

    k "T-Take it easy~ No need to rush♡"

    k "T-This is, nnh, enough for me♡ Honestly this is really. . . Taro♡♡"

    show tar3 5-3

    tar "I-Is it? S-Sorry if I'm doing anything weird. . . "

    show tar3 5-5

    k "W-Well, yeah, it's not what I'm used to~"

    show tar3 5-8

    "She winks at me after saying that."

    show tar3 5-5

    k "But you're still great♡"

    show tar3 5-4

    k "H-Haaa, shit. . . "

    show tar3 5-5

    k "H-Hey, Taro~ You can feel it right? My pussy tightening on your hand♡?"

    show tar3 5-4

    m ". . . "

    tar "Y-Yeah."

    show tar3 5-5

    k "That's how you know I'm feeling good."

    k "A-And honestly I'm about to, mmh, c-cum."

    show tar3 5-4

    "His fingers don't speed up. But [k] starts pushing herself down on him, pleasuring herself more and more."

    "She leans forward a bit."

    tar "W-Whoa!"

    k "H-Hehe~ You like that? "

    show tar3 5-10

    k "Haaa, aah, aah, s-shit~♡♡♡"

    tar "Y-Your vagina's. . .  Pulling me in-!"

    k "O-Oh, fuck, mmh, nnh, haa, haa♡♡♡"

    show tar3 5-9

    "She shuts her eyes and grits her teeth. Her body trembles, the desk chattering under her weight."

    k "Haaa, haaa, haaa♡♡♡"

    stop sound

    "Taro anxiously takes his finger out and lifts it."

    ". . . My girlfriend's juices are all over his fingers."

    show tar3 5-5

    k "Haaa, haa, s-see~?"

    k "You made me cum~ Even if it was your first time♡"

    show tar3 5-3

    tar "I-I did. . . ?"

    "He gulps again."

    "[k]'s eyes suddenly turn downward. Right at Taro's pitched tent."

    show tar3 5-7

    "She looks at me with expectant eyes, wondering if she can keep going."

    k "What do you think, [m]~?"

    if confidence >= 1:
        menu:
            "Go further":
                m "Go ahead, [k]."
    elif lenience >= 2:
        m "If you are, [k]. . ."

    k "Hehe~"

    show tar3 5-5

    k "Hey, Taro."

    show tar3 5-1

    tar "Y-Yes?"

    show tar3 5-5

    k "Can I jack you off?"

    show tar3 5-1

    tar ". . . "

    tar "E-E-Excuse me!?"

    show tar3 5-5

    k "I'm asking if I can take your dick out and give you a handjob~♡"

    k "Y'know, as a reward for making me cum♡"

    show tar3 5-1

    tar "!!!"

    "His mouth drops."

    "He stares at her. Then he looks at me."

    "I just nod at him."

    "He looks back and forth, over and over."

    tar "A-Are you serious!?"

    show tar3 5-5

    k "Yeah."

    k "Only if you want it, Taro~"

    show tar3 5-1

    tar "I-I! Of course I want it!"

    show tar3 5-5

    k "Okay~ I'll take it out now, okay?"

    show tar3 5-1

    tar "Y-Yes. . . "

    hide tar3 with dissolve

    "Taro stands, completely frozen."

    "[k] shoots me a smirk as she stands up, squats down, and starts taking his pants off."

    "And then, she lowers them."

    show tar3 6-2 with dissolve

    k "Ooh~"

    show tar3 6-1

    "His already erect cock springs out."

    "She lifts her hand up."

    "Then grabs his cock."

    "Taro flinches."
    show tar3 6-3

    "[k] looks up."

    play audio "Heartbeat.mp3"

    ". . . Holy shit."

    show tar3 6-1

    "[k] giggles as she inspects it."

    play audio "Heartbeat.mp3"

    ". . . "

    play audio "Heartbeat.mp3"

    ". . . "

    "[k]'s right next to another man's dick. . . "

    "Seeing my girlfriend do something like this is. . .  intense."

    show tar3 6-4

    k "I'm gonna start moving now, okay~?"

    play sound "wet.ogg"

    show tar3 6-3

    tar "Y-Y-Yes."

    show tar3 6-1

    "[k]'s face is red as she holds him."

    show tar3 6-2

    k "W-Wow~ "

    show tar3 6-1

    tar "I-I-Is it okay?"

    show tar3 6-2

    k "Hmm~ I've seen bigger."

    ###cheeky frame pause with images for wink animation

    show tar3 6-5
    $ renpy.pause(0.2)
    show tar3 6-6
    $ renpy.pause(0.2)
    show tar3 6-5

    "She winks at me as she says it."
    show tar3 6-3
    tar "I-Is it that bad?"

    show tar3 6-4

    k "Oh, not at all~"

    k "You're about the same size as my boyfriend."

    show tar3 6-3

    ". . . She's not wrong."

    tar "Really. . . ?"

    "He looks really relieved hearing that."

    "And his dick twitches at attention."

    show tar3 6-1

    k "Mmm. . . "

    k "T-This is. . .  Mh~"

    show tar3 6-4

    k "You're {i}really{/i} hard, Taro~"

    k "Mmh. . .  It's kinda making me wet. . . "

    show tar3 6-3

    "Taro grits his teeth."

    tar "S-Sorry. Give me a second. I might let loose any second now. . . "

    show tar3 6-4

    k "O-Oh, really? Okay. Just let me know when you're ready."

    show tar3 6-3

    tar "Yeah. . . "

    "He closes his eyes and takes a few deep breaths."

    show tar3 6-5

    "In the meantime, [k], while holding Taro's dick, looks to me."

    show tar3 6-7

    k "W-What do you think, [m]? Is this good?"

    show tar3 6-5

    if confidence >= 1:
        menu:
            "This is amazing":
                m "This is amazing, [k]."
    elif lenience >= 2:
        m "T-This is great, [k]. . ."

    show tar3 6-7

    k "H-Hehe~ I hope you keep enjoying it, then."

    show tar3 6-5

    tar "O-Okay. I think I'm ready."

    show tar3 6-4

    k "Alrighty~"

    show tar3 6-1

    "[k] turns her gaze back to Taro's dick and she starts stroking him."

    "She's slow and gentle, moving her hands up and down his shaft."

    "She gets close to his glands, then strokes down back to the base."

    "Taro lets out gasps of pleasure as she plays with him."

    show tar3 6-4

    k "W-What's wrong, Taro? Enjoying it?"

    tar "Y-Yes. . . ! "

    show tar3 6-2

    k "Hehe~ Your cock is twitching so much~"

    show tar3 6-1

    tar "I-I-"

    show tar3 6-4

    k "Can't help it. I know~"

    show tar3 6-2

    k "But you're doing really well for your first time!"

    show tar3 6-7

    k "You're lasting longer than my boyfriend did his first time~"

    show tar3 6-6

    "She grins at me."

    "That's because you were so insatiable you kissed me and jacked me off all at the same time."

    show tar3 6-4

    k "So? How is it, Taro? Your first handjob?"

    show tar3 6-3

    tar "I-It's too stimulating. . . "

    tar "Your hand is. . .  really warm."

    tar "I'm trying my best to hold myself back, but it's. . .  so difficult. . . "

    show tar3 6-4

    k "Is it?"

    show tar3 6-1

    "She gives him one big stroke. He gasps."

    tar "[k]. . . "

    show tar3 6-2

    k "I think it's about time don't you think? I don't wanna edge you for too long."

    show tar3 6-4

    k "Only if you want to~"

    show tar3 6-3

    tar "Y-Yes please. . . "

    show tar3 6-2

    k "Okay~! Here we go!"

    show tar3 6-1

    "[k] immediately speeds up and jacks him off much faster than before."

    "Taro grows weak in the knees as he bends a bit."

    "My girlfriend's tits shake gently as she puts effort into making Taro cum."
    
    show tar3 6-11

    k "Mmh, haa, haa. . . "

    play audio "Heartbeat.mp3"

    "For some reason she starts moaning instead of Taro."

    tar "[k], I-I can't!"

    show tar3 6-4

    k "G-Go ahead, Taro~ Let it out."

    show tar3 6-8
    $ renpy.pause(0.1)
    show tar3 6-9 with coom
    play audio "coom.ogg"
    stop sound

    "Taro grunts as cum soars out of his tip."

    k "W-Wow~!"

    show tar3 6-1

    "It flies and lands all over [k]."

    tar "H-Haa, I-I'm sorry, [k]. . . "

    "[k] just kneels there, staring at his cum-covered cock."

    k "Mmh. . .  Haa. . . "

    show tar3 6-5

    "She looks at me. "

    "She's asking something implicitly. "

    "And I know what she's asking."

    menu:
        "{color=#1659f5}Suck him clean, [k].":

            $ lewdness += 10
            $ lewdness_counter += 10

            m "Go ahead, [k]. You can clean him up."

            "Her eyes widen, and her blush intensifies."

            show tar3 6-12

            k "R-Really? Are you really okay with it?"

            m "I-I said it was. So if you want to, go ahead."

            show tar3 6-3

            "She smiles at me, then looks up at Taro."

            show tar3 6-4

            k "I'll give you a little more service for lasting so long, 'kay~?"

            "She closes her eyes, then. . . "

            show tar3 7-1 with dissolve

            "Takes his cock in her mouth."

            tar "W-WhoA!!!"

            "She did it so easily. . .  Did she want to do this from the start?"

            "Taro almost reaches for her head, but he couldn't. He's incapable of moving now."

            "[k] moves quick. She gently licks his cock and cleans up any leftover cum."

            k "Mmh, mmm, nngh~"

            "She moans as she slowly sucks him off."

            tar "This is. . .  Holy shit."

            show tar3 7-2

            k "Nnh, nn, mmmh~"

            "Eventually, she gulps."

            "Then, she takes it out of her mouth and sighs."

            k "Haaa. . . "

            show tar3 7-3

            k "L-Look. All clean~"

            "His dick is covered in her saliva."

            "My girlfriend's saliva."

            "Hold it, me. . .  I can't bust just by looking at this."

            tar "I-I. . .  "

            show tar3 7-2

            k "A-Ah, sorry. I should've asked first."

            tar "No, it's fine it's just. . . "

            tar "That was amazing."

            tar "Too amazing."

            hide tar3
            $ ex = "horngrin"
            $ outfit = "skirtbra"
            show kanade outfit ex at center
            with dissolve

        "We're done for now. . .":

            m "Let's take it easy for today. "

            hide tar3
            $ ex = "hornihtalk"
            $ outfit = "skirtbra"
            show kanade outfit ex at center
            with dissolve

            k "Okay~"

            $ ex = "horngrin"

            "She stands up and starts cleaning herself off with some tissues she had in her bag."

            $ ex = "hornihtalk"

            k "We don't wanna overwhelm you so soon, right, Taro?"

            $ ex = "horngrin"

            tar "Y-Yes. . . "

            "[k] offers him some tissues as well, and he cleans himself up."

            $ ex = "happytalk"

            k "So? How was it?"

            $ ex = "grin"

            tar "That was amazing."

            tar "Too amazing."

    $ ex = "happytalkce"
    
    tar "T-Thank you! Seriously!!!"

    $ ex = "grin"

    tar "I-I'll head out now, okay? Thank you!"

    "He swiftly packs all his things up and leaves the room."

    "Now it's just the two of us in the room."

    hide kanade with dissolve

    "[k] silently puts her shirt back on."

    "The silence and shuffling in the room. . .  kinda turns me on."
    $ outfit = "school"
    show kanade outfit ex at center with dissolve

    "When she's ready, she turns and stands next to me."

    $ ex = "happytalk"

    k "H-How about you, [m]? How was that?"

    $ ex = "neutral"

    menu:
        "Really hot.":
                    
            m "That was really hot, [k]. . . "

    $ ex = "happytalk"

    k "Really?"

    $ ex = "grin"

    m "Yeah. . .  Seeing you be so assertive with another guy is really fucking hot."

    "I bring her in close and I kiss her."

    $ ex = "kiss"

    $ renpy.pause(0.5)

    $ ex = "sur"

    "Her eyes widen."

    $ ex = "grince"

    "Then she throws her arms around me."

    $ ex = "hornihtalk"

    k "H-Hey, you've got a condom, right?"

    k "Let's fuck. Now. I'm seriously horny."

    $ ex = "horni"

    m "R-Right. Sure."

    stop music fadeout(5)

    "After that, the two of us had sex until school was closed. . . "

    "+[lewdness_counter] Lewdness"

    $ lewdness_counter = 0

    $ renpy.end_replay()

    jump decidenextday


    ###Kiss Label

    label TaroFirstKissKanade:

    "[k] slowly approaches him, and taps on his chin."

    hide tar3
    $ outfit = "skirtbra"
    $ ex = "hornihtalk"
    show kanade outfit ex at center 
    with dissolve

    $ ex = "horngrin"

    k "Why don't we kiss first? To really get the mood going~?"

    play audio "Heartbeat.mp3"

    "!!!"

    tar "Huh?!{nw}"

    m "W-What?!"

    "[k] looks at me with a grin. "

    tar "Y-You can't be serious."

    $ ex = "hornihtalk"

    k "I am~ Ah, but only if my boyfriend's okay with it."

    k "What do you say, [m]? Is it okay if I Taro~?"

    ". . ."

    menu:
        "{color=#1659f5}I-It's okay. . .":
            m "S-Sure. . ."

            $ ex = "hornihtalk"

            k "! ! ! O-Oh, really?"

            k "Are you sure?"

            if FirstKissHappened == False:
    
                k "T-This'll be my first kiss with another guy, wouldn't it?"

                m "Yes. . ."

            k "You can say no if you want."
            
            $ ex = "horngrin"

            m "I-It's okay. . . As long as you're okay with it and you want it, I want to see it."

            k ". . . ♡♡♡"

            $ ex = "hornihtalk"
            
            k "Yay~! If you're really okay with it, then I'll do it~♡"

            jump tarokissdaboysagain

        "N-No. . . I don't want you to.":
            
            $ confidence += 1

            "That. . . gave me a heart attack. But I'm not ready for her to do something like that yet. . . I don't want to see her be so intimate with someone else, yet."

            m "N-No. . . I kinda don't want you to. . ."

            $ ex = "happytalk"

            k "! ! ! Oh, okay~ It was just a suggestion. But if you don't want me to, that's okay~"

            k "Sorry Taro. You heard him. I feel bad for blue balling you if you wanted it~"

            $ ex = "grin"

            tar "N-No it's fine! I-I'll follow anything you guys ask! I'm just glad I get to do this!!"

            $ ex = "happytalkce"

            k "Oh really~? Good boy!"

            $ ex = "happytalk"

            k "I'll treat you well then~"
            $ ex = "grin"

            k "Now then~"

            hide kanade with dissolve
            
            jump tarofirstkissevent1

    label TaroFirstKiss:

    hide tar3
    $ outfit = "skirtbra"
    $ ex = "neutral"
    show kanade outfit ex at center 
    with dissolve

    k "Hmm?"

    play audio "Heartbeat.mp3"

    m "What about. . .  a kiss?"

    $ ex = "sur"

    tar "Wha-!?"

    $ ex = "sur-talk"

    k "H-Huh?"

    $ ex = "sur"

    "[k] looks really surprised I suggested it."

    $ ex = "sur-talk"

    k "A-Are you serious, [m]?"

    menu:
        "{color=#1659f5}Yeah.":
            m "Yeah. . . "
        "O-On second thought. . .":

            m "A-Actually, nevermind. I don't know why I said that."

            $ ex = "happytalk"

            k "I mean, I don't mind. But if you say no, then I won't."

            $ ex = "smugtalk"

            k "But now I feel bad for Taro now that he knows he can actually kiss me~"

            $ ex = "smug"

            tar "N-No it's fine! I-I'll follow anything you guys ask! I'm just glad I get to do this!!"

            $ ex = "happytalk"

            k "Oh really~? Good boy!"

            k "I'll treat you well then~"

            $ ex = "grin"

            k "Now then~"

            hide kanade with dissolve
            
            jump tarofirstkissevent1

    if FirstKissHappened == False:

        $ ex = "horniom"
    
        k "T-This'll be my first kiss with another guy, wouldn't it?"

        k "And it's still okay?"

        $ ex = "horni"

        m "Yeah. . . "

        m "As long as you're okay with it, [k]."

        $ ex = "horngrin"

        k ". . . ♡♡♡"

    $ ex = "hornihtalk"

    k ". . . Okay."

    k "If you want me to, then I'll do it~♡"

    label tarokissdaboysagain:

    if FirstKissHappened == False:

        $ FirstKissHappened = True
        $ FirstKiss = "Taro"

    $ lewdness += 10
    $ lewdness_counter += 10

    k "What about you, Taro?"

    k "I won't kiss you if you don't."

    $ ex = "horngrin"

    tar "I-I-I'm okay with it!!"

    $ ex = "hornihtalk"

    k "Yay~♡"

    $ ex = "horngrin"

    play audio "Heartbeat.mp3"

    "[k] approaches him, takes his arms and wraps them around her waist."

    "They're close. . .  Practically hugging."

    $ ex = "hornihtalk"

    k "Hehe~ You're blushing so much, Taro♡"

    $ ex = "horngrin"

    tar "I-I can't help it. . . "

    tar "I-I'm not used to being so close like this."

    $ ex = "hornihtalk"

    k "Hehe~ You're so cute♡"

    play audio "Heartbeat.mp3"

    "She puts a hand on his chest, and she sighs."

    $ ex = "horniom"

    k "Haaa. . . "

    $ ex = "horni"

    m "[k]?"

    $ ex = "horniom"

    k "S-Sorry."

    $ ex = "hornihtalk"

    k "I-I mean, I'm still not used to this either."

    play audio "Heartbeat.mp3"

    k "Being so close to another guy gets me horny, too, y'know♡"

    $ ex = "horni"

    tar "[k]. . . "

    "Seeing it like this turns me on, too. . . "

    "My girlfriend in just a bra and skirt sticking so close to another man. . . "

    "Hot."

    $ ex = "hornihtalk"

    k "Nn, o-okay. Ready, Taro?"

    $ ex = "horni"

    tar "Y-Yes. . . "

    "She giggles as she hugs him tightly, wrapping her arms around his neck."

    "Their faces come close, their lips almost touching."

    "[k] gives me one last glance. . . "

    "They both close their eyes. . . "

    show tar3 4-1 with fastdissolve

    "Then she kisses him."

    $ renpy.pause(.2)

    show tar3 4-2

    k "Mm, mm!!!♡♡♡"

    "[k]'s eyes instantly shoot open."

    show tar3 4-3

    "Despite her look, she continues kissing him."

    "Lightly. Gently. Delicately."

    "But despite that, her breathing grows heavy."

    "And her eyes glass over. . . "

    k "Mmm, mmh, mmh♡"

    "Taro, feeling braver because of [k]'s actions, grabs her waist tighter."

    show tar3 4-1

    "And he kisses her deeper."

    k "Mmh, nnh, mmmn♡♡♡"

    "She's moaning as she kisses him."

    show tar3 4-3

    "What's. . .  what's going on?"

    show tar3 4-1

    "My girlfriend's getting turned on just by kissing another guy. . . ?"

    m "[k]?"

    "She pushes him back a little and takes some time to breathe."
    $ ex = "hornytongue"
    hide tar3
    show kanade outfit ex at center
    with dissolve

    k "Mmm, haaa, haaa. . . "

    $ ex = "horny"

    k "J-Jeez, haa, haa. . . ♡"

    $ ex = "hornymc"

    m "W-What happened?"

    $ ex = "horny"

    k ". . . I'm really wet."

    $ ex = "horni"

    "She glances at me and grins slightly."

    $ ex = "hornihtalk"

    k "{i}Really{/i} wet♡"

    $ ex = "horngrin"

    "She turns back to Taro and taps him on the shoulder."

    tar "S-Sorry, did I do something wrong?"

    $ ex = "horniom"

    k "No~ The opposite."

    k "Were you lying to me? Have you actually had a girlfriend before?"

    $ ex = "horni"

    tar "N-No?"

    tar "W-Why?"

    k "Mm. . . "

    "She puts a hand on his chest and sighs."

    $ ex = "hornihtalk"

    k "The way you kiss can drive any girl insane♡"

    $ ex = "horngrin"

    tar ". . . What?"

    tar "I-Is that a thing? How does that work?"

    $ ex = "horniom"

    k "I dunno either. But that's just how it is~"

    $ ex = "hornihtalk"

    k "It's just. . .  electrifying♡"

    k "It's just so. . .  warm and hot."

    if FirstKissHappened:
        
        k "You're. . .  the best kisser compared to the others♡"

    $ ex = "smugtalk"

    k "Maybe even better than my boyfriend's~?"

    $ ex = "smug"

    "She smirks at me."

    m ". . . "

    $ ex = "happytalkce"

    k "Just kidding♡ Of course [m]'s still the best."

    $ ex = "hornihtalk"

    k "But you're still {i}really{/i} good~♡"

    k "And if this is your first time. . .  "

    $ ex = "kiss"

    "She instantly trembles as their lips connect once more."

    $ ex = "horny"

    k "Mmh♡♡♡"

    $ ex = "hornymc"

    "She buckles and lets him go only after a few seconds."

    $ ex = "hornihtalk"

    k "I-I can't wait to see what happens if you get better~♡♡♡"

    $ ex = "horni"

    tar"R-Really?"

    tar "T-Then I'll do my best!"

    $ ex = "hornihtalk"

    k "Good~♡"

    k "Now then~"

    hide kanade with dissolve

    jump tarofirstkissevent1