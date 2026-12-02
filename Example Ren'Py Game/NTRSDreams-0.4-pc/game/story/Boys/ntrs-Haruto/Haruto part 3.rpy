label Haruto3:

    $ lewdness += 30
    $ lewdness_counter += 30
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
    show haruto at left
    $ ex = "neutral"
    show kanade outfit ex at right
    with fade

    show haruto talk

    har "Haaa another day of cleaning done. . . "
    show haruto 

    "I was anticipating Haruto to try something as soon as we walked in, but he didn't."

    "The three of us just got to work and finished everything up."

    "I'm curious as to why he hasn't tried anything, but if he doesn't want to, then. . . "

    show haruto talk

    har "*Cough*"

    show haruto 

    m "Hmm?"

    show haruto htalk

    har "S-Say, um, [k]. . .  "

    show haruto 

    "She spins around and walks up to him."

    $ ex = "smugtalk"

    k "Yeah?"

    $ ex = "smug"

    show haruto htalk

    har "We finished everything up, right? So can we uh. . .  Can we do more stuff today?"

    stop music fadeout(5)

    show haruto 

    $ ex = "grin"

    "Her eyes light up and she looks at me."

    "She grins and looks back at him."

    $ ex = "smugtalk"

    k "You're gonna have to be clearer, Haruto~"

    k "What exactly do you want?"

    $ ex = "smug"

    har ". . . "

    show haruto htalk

    play audio "Heartbeat.mp3"

    play music sex

    har "Can you. . .  jack me off?"

    show haruto 

    $ ex = "talk"

    k "Oh~"

    $ ex = "happytalk"

    k "What do you think, [m]?"

    $ ex = "grin"

    if confidence >= 1:
        menu: 
            "Go for it.":
                m "Go for it, [k]."
    elif lenience >= 1:

        m "Y-Yeah. If you want to, it's fine."

    $ ex = "happytalk"

    k "Hehe~ Okay."

    $ ex = "smugtalk"

    k "So? Are you hard already, Haruto?"

    $ ex = "grin"

    show haruto htalk

    har "U-Um. . .  Y-Yeah. . . "
    show haruto 
    $ ex = "smugtalk"

    k "Hmm, I feel like I can help you a little more, though."

    k "Hehe, how about I do this?"

    hide kanade
    hide haruto
    show har3 1-3
    with dissolve

    play audio "Heartbeat.mp3"

    "My girlfriend unbuttons her shirt, one by one."

    show har3 1-1

    "Haruto and I watch with wide eyes as she teases us by moving slowly."

    "Her black bra slowly comes into view as her shirt comes undone."

    "Then, she takes her shirt off."
    $ ex = "smugtalk"
    $ outfit = "skirtbra"
    hide har3
    show kanade outfit ex at center 
    with dissolve

    k "Haa, so much more comfortable~"

    $ ex = "smug"

    "She giggles as she daintily puts her shirt on one of the tables."

    $ ex = "smugtalk"

    k "See? Get a good view?"

    $ ex = "smug"

    har "Y-Yeah. . . "

    $ ex = "smugtalk"

    k "Do you want to touch me? Like last time?"

    $ ex = "happytalk"

    k "It'll feel less gross now that I'm all dry~"

    $ ex = "grin"

    har "It wasn't gross last time!!"

    har "But uh, sure."

    har "Since you're gonna jack me off, I feel like I should turn you on first. . . "

    $ ex = "horngrin"

    "[k] gulps and looks at me."

    $ ex = "hornihtalk"

    k "Y-You wanna finger me?"

    $ ex = "horngrin"

    har "Yeah. . .  I wanna keep practicing. So I can get revenge on Risa someday. . . "

    $ ex = "horniom"

    k "Hey~ It's not fair if you do that. If you're gonna finger me, do it 'cause you wanna make me feel good."

    $ ex = "horngrin"

    play audio "Heartbeat.mp3"

    "She grins at me and has a smug look on her face."
    $ ex = "hornihtalk"

    k "I don't want you thinking about other girls~"

    $ ex = "horngrin"

    "That's. . . a real strange thing to say in this situation, [k]. . ."

    har "S-Sure. . .  "

    $ ex = "hornihtalk"

    k "Good. Mmh, I kinda don't want you to see Risa again and just be with me~"

    $ ex = "horngrin"

    play audio "Heartbeat.mp3"

    m ". . . "

    "Fucking hell, [k]."

    "She scans my face and giggles."

    $ ex = "horngrin"

    k "Hehe~"

    $ ex = "hornihtalk"

    k "Anyway~"

    $ ex = "horngrin"

    "She breaks into a seductive grin, her face flushed."

    $ ex = "horniom"

    k "Mmh, haa, a-ah, shit I'm already getting turned on~"

    $ ex = "horngrin"

    play audio "bedshove.mp3"

    "She walks up to Haruto and shoves him back onto the chair behind him."

    $ ex = "hornihtalk"

    k "Haa, haaa, b-but we can't have fun by ourselves right?"

    k "Not while my boyfriend's here, haa♡♡"

    $ ex = "horngrin"

    play audio "Heartbeat.mp3"

    "I gulp. My throat going dry."
    hide kanade
    show har3 2-1
    with dissolve

    play audio "Heartbeat.mp3"

    "My girlfriend giggles as she climbs onto Haruto's lap and sits down."

    "She takes her panties off right away, her juices dripping down. . . "

    "And she spreads her legs, wide open to me."

    m "[k]. . . "

    show har3 2-9

    k "D-Do you like this, [m]?"

    k "Haa, haa♡"

    show har3 2-1

    if confidence >= 1:
        menu:
            "I love you.":
                m "I love you."

                k "♡♡♡♡♡"

                show har3 2-9

                k "Mmh, haa, haa, I love you, too~♡"

    elif lenience >= 2:
        m "I love it. . . "

        show har3 2-9

        k "Mmh, haa, haa, I love you♡"

        m "I love you, too."

    show har3 2-1

    har "Fuck. . ."

    show har3 2-10

    k "Hehe~ Jealous, Haruto?"

    show har3 2-11

    har "Of course I am."

    har "Ah shit, but I can't complain. . .  If it weren't for [m] I wouldn't even be able to do this shit."

    har "You're a real bro, dude."

    m "R-Right. . . "

    show har3 2-1

    play audio "Heartbeat.mp3"

    k "Hehe~♡ My boyfriend's the best after all♡"

    har "Gah, whatever. . .  Are you ready?"

    show har3 2-12

    k "Mmh, haa, haaa, I-I dunno actually♡ Being in this position's a little embarrassing♡♡"

    m "We can stop if you need to, [k]."

    show har3 2-9

    k "Mmh, I know♡ Haa, this is just more exciting♡"

    k "I-I'm ready, Haruto~ Do your worst!"

    har "Well, shit, if you say so!"

    play audio "pen.ogg"

    "Unlike before, he immediately inserts his fingers into her pussy."
    play sound "wet.ogg" loop
    show har3 2-6

    k "F-Fuck!!!♡♡♡♡♡"

    show har3 2-5

    k "Haa, haaa, H-Haruto, s-shit♡♡♡"

    "I gulp as my girlfriend trembles at the mercy of another guy."
    
    show har3 2-4

    k "Haa, haa, nngh♡"

    har "Holy shit, you're wetter than yesterday. . . !"

    show har3 2-6

    k "Haa, haa, I-I can't help it♡♡♡"

    show har3 2-7

    k "Oh, fuck, haa, haa♡♡♡"

    show har3 2-4

    k "Your fingers are, haaa, way too good♡♡"

    har "Shit. . .  Keep it together, keep it together."

    "Haruto hunches over, intensifying his fingers. "

    "The sounds of her wet pussy make my dick twitch."

    show har3 2-6

    k "F-Fuck, haa, so stiff, haa, haa♡♡♡"

    show har3 2-7

    k "H-Haruto, haa, haa♡♡♡"

    "I gulp again."

    m "I-Is he really that good, [k]?"

    k "Haa, haaa, haaa♡♡♡"

    show har3 2-6

    k "S-Sorry, haa, y-yeah♡"

    k "Mmh, nnh, haa, almost as good as you, haa, aahn♡"

    "Haruto grits his teeth. Out of frustration or concentration, I don't know."

    "But as he does so, he leans into her and pushes his fingers deeper inside."

    show har3 2-7

    k "FUCK!♡♡♡"

    "She shuts her eyes and grits her teeth."

    "Her body trembles in his lap."

    play audio "Heartbeat.mp3"

    stop sound

    "My girlfriend. . .  quivering in another man's lap."

    show har3 2-8

    k "Haa, haaa, haaa♡"

    show har3 2-6

    "Her eyes look glassy. But she still smiles and looks me in the eyes."

    show har3 2-10

    k "Haaa♡That was so good~"

    show har3 2-11

    "She takes deep breaths for a few seconds. "

    "Haruto is almost stunned seeing how well he'd done."

    "Then. . . "

    show har3 2-10

    k "Haruto. Get up."

    show har3 2-11

    har "W-Wha?"

    show har3 2-10

    k "Hehe~ My turn."
    $ outfit = "skirtbra"
    $ ex = "horny"
    hide har3
    show kanade outfit ex at center 
    with dissolve

    k "Take your pants off~ I want to jack you off♡"

    $ ex = "hornymc"

    har "Holy shit. Okay."

    "He gets off the chair and fumbles around his buckle."

    "While he does that, [k] looks at me with a thirst in her eyes."

    $ ex = "horngrin"

    "{i}After him it's your turn{/i}"

    "That's what she's telling me."

    ". . . "

    "Haruto gets his pants off, now just in his boxers."

    "[k] grins and pushes him against the table."

    har "W-What?!"

    "She reaches up and grabs his boxers for him."

    ". . . This is such an insane sight. . . "

    $ ex = "horni"

    k "Hmm, hmm~"

    har "D-Damn. . .  {i}the{/i} [k] is doin' this for me. . . "

    hide kanade
    show har3 3-2
    with dissolve

    "Then. . .  she takes his cock out."

    show har3 3-3

    k "W-Wow~"

    show har3 3-2

    "It's a bit bigger than mine."

    "And girthier. . . "

    show har3 3-3

    k "I-I'm touching you now, okay?"

    show har3 3-2

    har "Please!!"

    "She hesitantly lifts her hand then gently wraps her soft fingers around his member."

    show har3 3-1

    ". . . "

    "Haruto grunts at her touch."

    show har3 3-4

    k "Haa~"

    ". . . I might need training myself if I get to see more of this."

    show har3 3-3

    k "Hehe~ You're looking pretty cute, Haruto."

    show har3 3-5

    har "W-What're you talkin' about?! Cute?!"

    show har3 3-3

    k "Yeah~ I like confident guys, but guys who try their best are really cute, too."

    show har3 3-5

    har "F-For real?! I can't help it!"

    ". . . Which one am I in her eyes?"

    show har3 3-4

    k "Hehe~ I'm gonna move now, 'kay?"

    show har3 3-2

    har "Y-Yeah. . . "

    "My girlfriend slowly, gently, starts jerking another guy off."

    play sound "wet.ogg" loop

    har "I feel like I'm gonna nut any second now. Your hand's so fuckin' soft and warm. . . "

    show har3 3-3

    k "Really? Thanks~"

    show har3 3-4

    k "W-Wow, though. . .  Your cock is. . .  really nice♡"

    play audio "Heartbeat.mp3"

    show har3 3-9

    "She sneaks a grin at me after saying that."

    "She's in heat. But she's still looking at me with a cock in her hand. . . "

    ". . . Keep it together."

    show har3 3-1

    "[k] looks at it in awe, a deep blush rising in her face."

    "She gulps audibly as she inspects it."

    "She instinctively starts rubbing her legs together just by looking at it. . . "

    "My girlfriend's too much."

    har "U-Um. . .  How is it?"

    show har3 3-4

    k "I-It's pretty big. "

    "She glances at me with a smug look before looking back up at him."

    show har3 3-7

    k "Just a bit bigger than my boyfriend's~♡"

    show har3 3-9

    har "Holy shit are you serious? So I'm better than him?!"

    show har3 3-3

    k "Is that something to be proud of? It all depends on how {i}you{/i} do, Haruto."

    show har3 3-1

    har "R-Right. Right. Shut up me. Foo, foo. . . "

    "He takes short breaths to get his excitement down."

    "But. . . "

    "His dick twitches as [k] accidentally breathes on it."

    har "Shit, man!"

    "Yeah, I don't know how you can calm down with a girl as hot as [k] in front of you. . . "

    show har3 3-3

    k "O-Oop. Sorry. Was a little breath too much for you~?"

    show har3 3-5

    "She's egging him on."

    "Haruto grits his teeth and shakes his head."

    har "Keep it together me!! This is for sex!!"

    show har3 3-1

    k "Mmh~ Haa. . . "

    menu:
        "Egg her on a bit":
                
            m "What's wrong, [k]? Is Haruto's dick getting you excited?"

            if lenience >= 2:
                $ confidence += 1

                show har3 3-7
                k "H-Huh?"

                show har3 3-9

                "She looked confused for a second, but when she saw my face, she grinned."
            
            show har3 3-7

            k "Y-Yeah. . .  I mean, I can't help but imagine something like this going inside me. . . ♡♡♡"
        
        "Let her keep going":
            
            "[k] looks at me. I can tell she's incredibly horny."

            show har3 3-7

            k "S-Sorry, [m]. I really am getting turned on. . . "

            show har3 3-6

            m "That's okay, [k]. . .  T-That's what I want. . . "
    show har3 3-5

    "Then she looks back at Haruto and nods."

    "She gently moves her hands, all the way across his shaft."

    show har3 3-4

    k "Hehe~ You're twitching more, Haruto."

    show har3 3-1

    har "Please don't talk. I'm concentrating."

    show har3 3-4

    k "Y-Yeah, sure. . . "

    show har3 3-5

    "Haruto's really holding on this time. It's almost insane how long he's lasting."

    "But. . .  the more this goes on, the more [k] gets horny."

    "[k]'s face is completely red now."

    "She's completely silent, jacking him off slowly."

    har "F-Fuck. . . "

    "It's almost as if she's in a trance."

    show har3 3-8

    "Her gaze is fully locked on to his dick."

    "I can only imagine what she's thinking about."

    "[k] rubs her legs together again."

    "Her left hand reaches down to touch herself, but she shakes her head and restrains herself."

    ". . . I wouldn't have minded, but if she's holding back, then that's fine."

    "The fact that she's so horny just giving a handjob is enough for me."

    show har3 3-4

    k "Haa, haa, haa. . . "

    "Her breaths get heavy. And as they do, her hand speeds up."

    har "W-Wait, [k]! "

    show har3 3-3

    k "Sorry, Haruto. . .  You've done great. If you don't cum, soon. . .  I'm gonna want to do more."

    show har3 3-9

    "She side eyes me with a grin."

    show har3 3-3

    k "Your cock is so nice I can't help it either~"

    show har3 3-8

    k "C'mon, Haruto~ "

    k "Cum for me. Show me how you cum."

    show har3 3-1

    har "S-Shit, [k]!"

    har "Fuck it! I can't take it!"

    show har3 3-10 
    $ renpy.pause(0.2)
    show har3 3-11 with coom
    play audio "coom.ogg"
    stop sound

    "Haruto bends his hips back as cum shoots out of his tip. "

    "One, two, three. . .  Four spurts."

    show har3 3-12

    "Massive loads of cum spray all over [k]'s face and clothes."

    "Haa, haaa. . . "

    "It takes her a moment to register what's going on."

    show har3 3-13

    "But. . .  she looks at me."

    show har3 3-7

    k "W-What should I do, [m]?"

    show har3 3-13

    m ". . . "

    $ rngnumber = renpy.random.randint(1, 2)

    if confidence >= 1:
        menu:
            "{color=#1659f5}Suck him clean.":

                m "L-Lick the cum and suck him clean, [k]."

                show har3 3-7

                k "I-Is that really okay?"

                show har3 3-13

                m "Yeah. If you're okay with it."

                label HarutoCumClean1:
                $ lewdness += 10
                $ lewdness_counter += 10

                k "Mmh~♡"

                hide har3 with dissolve

                "She smiles as she opens her mouth and seductively licks her lips."

                play audio "Heartbeat.mp3"

                "Then, as if she's done it many times before, she laps up the semen all over her."

                "She grabs at drops with her fingers and inspects it, spreading it between her fingers."

                m "Shit, [k]. . . "

                show har3 4-1 with dissolve

                "She puts it in her mouth and moans."

                k "H-Haruto~ "

                "She moves forward, opens her mouth, and takes his cock in."

                har "H-Holy shit!!"

                show har3 4-2
                play audio "coom.ogg"

                "His eyes flicker and he grunts. He cums once again."

                k "MMmmh~~!♡♡♡"

                "Cum shoots inside her mouth."

                show har3 4-3

                "She closes her eyes and starts licking his member cleanly."

                k "Mmh, aaahn~"

                "Her lips circle around his dick, going over every vein and bump."

                "This is fucking insane."

                "Eventually, she finishes and gulps."

                "Then she opens her mouth to show she. . .  swallowed it."

                show har3 4-4

                k "Haa, haa, haaa ♡♡♡"

                har "U-Um. . .  "

                m "[k]. . . "

                "Hearing my voice, she simply nods and stands up."
                $ ex = "hornihtalk"
                hide har3
                show kanade outfit ex at center 
                with dissolve

                k "S-Sorry. Got a bit into it there, hehe~"

                k "But that's what you wanted right, [m]?"

                $ ex = "horngrin"

                m "Yeah. . .  I love you."

                $ ex = "hornihtalk"

                k "Mmhn~♡ I love you, too~"

                $ ex = "horngrin"

                har "Damn. . .  Why do I feel bad. . . "

                har "Gah, whatever! Thanks [k]!! I feel like I can do better next time!"

                $ ex = "hornihtalk"

                play audio "Heartbeat.mp3"

                k "Y-Yeah. Great job, Haruto. Um. . .  Next time, is it okay if we have sex, [m]?"

                $ ex = "horngrin"

                "She looks at me expectantly."

                "My heart jumps in my throat."

                m "O-Oh, um. . .  If you want to."

            "Clean him with tissues.":
                
                m "Let's just clean you up with tissues."

                hide har3
                $ ex = "hornihtalk"
                show kanade outfit ex at center

                k "Okay~"

                $ ex = "horngrin"
                
                label HarutoTissueClean:

                "I break out a packet of tissues and hand it to the both of them."

                $ ex = "hornihtalk"

                k "Jeez, you really let out a lot, Haruto~"

                $ ex = "horngrin"

                har "Can't help it. You're hot. I've been saving. So no shit there's a lot!!"

                $ ex = "hornihtalk"

                k "Hehe~ That so?"

                k "W-Well, make sure you save even more for next time."

                $ ex = "horniom"

                k "Because, uh. . .  I'd want to have sex next time."

                $ ex = "hornihtalk"

                k "Is that okay, [m]?"

                $ ex = "horngrin"

                m "Y-Yeah. . .  If you really want to."

    elif lenience >= 2:

        m "W-Well. . .  I'm okay with whatever you want to do, [k]. . . "

        "She smiles at me and looks back at Haruto."

        if rng == 1:

            k "Then. . .  I'm gonna clean him up okay? With my mouth♡"

            m "!!"

            m "S-Sure."

            jump HarutoCumClean1

        else:

            k "I-I'll just clean up with tissues."

            m "Okay. . .  Sounds good."

            jump HarutoTissueClean

    $ ex = "horngrin"
    

    m "But we should be ready before we do it."

    m "B-Because. . .  I won't hold back either when you do."

    $ ex = "hornihtalk"

    k "Hehe~♡ Sure."

    k "You okay with that, Haruto?"

    $ ex = "horngrin"

    har "Y-Yes, ma'am! Let's do it! Fuck yeah!!!"

    "With that, he fixes his clothes, packs his things up, and swiftly leaves."

    $ ex = "horni"

    "[k] trudges over to me and buries her head in my chest."

    ". . . "

    $ ex = "horniom"

    k "I'm horny."

    $ ex = "horni"

    m "I-I know."

    "She's really warm."

    m "Was his cock that good to handle?"

    $ ex = "horniom"

    k "I. . .  I don't know. It felt kinda. . .  right. My body was itching to do more with it."

    $ ex = "hornihtalk"

    k "But that's just 'cause you were here to watch me, [m]~♡"

    k "Yours is still the best."

    $ ex = "horngrin"

    m "T-Thanks. . . "

    $ ex = "horniom"

    k "So."

    $ ex = "hornihtalk"

    k "Let's fuck."

    $ ex = "grin"

    "After that, [k] had her way with me and was finally satisfied just before school closed down. . . "

    stop music fadeout(5)

    "+[lewdness_counter] Lewdness"
    $ lewdness_counter = 0

    $ Haruto = 3

    $ outfit = "school"

    $ renpy.end_replay()

    jump decidenextday