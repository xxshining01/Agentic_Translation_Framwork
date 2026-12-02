label Haruto2:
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
    show kanade outfit ex at right
    $ ex = "grin"
    with fade
    
    $ lewdness_counter += 30
    $ lewdness += 30

    

    "As soon as we walked in, the air around us was tense."

    "Well, except for [k]."

    $ ex = "grince"

    "She was just her usual self, smiling and acting as if nothing was wrong."

    $ ex = "happytalk"

    k "Okay! What're we doing today?"

    $ ex = "grin"

    show haruto htalk

    har "R-Right. We gotta wipe down all the tables today. "

    har "It's gonna be extra shit, 'cause you know how some of us are."

    show haruto
    $ ex = "happytalk"

    k "Ugh, gross~"

    $ ex = "happytalkce"

    k "I wonder if I can find some stuff to mess with Anzu, hehe~"

    $ ex = "grin"

    m "How should we split up?"

    show haruto htalk

    har "Let's just do it row by row man, no fancy shit."

    har "But, uh. . . "

    show haruto

    "He looks awkwardly again between me and [k]."

    $ ex = "smug"

    "He wants more time with her."

    $ ex = "grin"

    "[k] grins and just shrugs."

    "I can hear her now. "

    "Imaginary [k]" "{i}If he wants something, he needs to say it{/i}"

    "Seeing as he isn't, [k] and I just turn to the tables and get to work."

    hide kanade
    with dissolve

    "[k] knowingly gets to work on the tables next to Haruto."

    ". . . "

    show haruto pis

    "Haruto looks frustrated, but he just shakes his head and starts working on the tables, too."

    "I crack my knuckles and start as well."

    scene bg classroom day with fade

    centered "{color=#ffffff}A few minutes later"

    $ ex = "sadbigsigh"

    show kanade outfit ex at right with dissolve

    k "Haa, haa. . . "

    show kanade at left with shortmove

    k "Aaaah, so tired. . . "

    $ ex = "pout"

    show haruto talk at right with moveinright

    har "Why's everyone so fuckin' nasty. . . "

    show haruto

    m "Seriously. . . "

    hide kanade with dissolve

    "It's been rough so far."

    "I never realized how dirty these were until I saw how ugly the rag got."

    k "Mmmh~!"

    show haruto talk

    har "Holy shit. . . "

    stop music fadeout(5)

    "I hear Haruto say something under his breath."

    hide haruto

    show har2 1-1
    with dissolve
    play audio "Heartbeat.mp3"

    "I look to see [k] leaning and stretching on the table she just cleaned."

    "She leaned so far that she's flashing the both of us."

    "God damn. . .  She's really putting it out there."

    "Her panties cling really tight to her. So much that we can see her cameltoe. . . "

    "I can tell [k]'s genuinely tired, so I don't know if she's doing this on purpose or not."

    har "Shit man. . . "

    "Haruto backs up and stands next to me."

    har "Dude. Listen. Are you guys serious?"

    m "A-About what specifically?"

    har "Bro, be real."

    har "About. . .  you being fine with other guys messing with her."

    play audio "Heartbeat.mp3"

    m ". . . "

    

    m "Hey, [k]."
    show har2 1-2 with fastdissolve
    "[k] turns back, looking confused for a second."

    show har2 1-3

    "But when she sees my face, her eyes light up and she grins."

    har "W-What!? Dude!"

    m "It's just better if we talk while she's here."
    $ ex = "smugtalk"
    hide har2
    show kanade outfit ex at left 
    show haruto talk at right
    with dissolve

    k "Hm? Talking about me?"

    k "What Haruto, you like the view?"

    k "Get too horny~?"

    $ ex = "smug"

    "She grins and pokes at him."

    har "So you knew we were looking."
    show haruto 
    
    $ ex = "happytalk"

    k "Duh. I'm tired. Not stupid."

    k "Anyways, what're you guys talking about?"

    show haruto talk

    $ ex = "neutral"

    har "I-I, uh. . . "

    har "Man, fuck it!"

    $ ex = "sur"

    har "I was asking if you guys were like, for real about this whole experimenting shit."

    har "I told you! You're hot as fuck!"

    $ ex = "grin"

    har "I. . .  I'm just wondering if we can skip the bullshit and have fun now."

    show haruto 

    $ ex = "happytalkce"

    k "Wow~! You finally said it! "

    $ ex = "grin"

    show haruto talk

    har "Wha?"

    show haruto 

    m "[k] wanted you to ask first before we did anything."

    show haruto talk

    har "Really?"

    show haruto 

    $ ex = "happytalk"

    k "Yeah~ It'd turn me on if you're a bit more confident."

    $ ex = "smugtalk"

    k "I mean, I'm always horny, but it's way better if you step up♡"

    $ ex = "grin"
    show haruto talk

    har "Shit. . .  For real?"

    show haruto 

    $ ex = "happytalk"

    k "Right, [m]?"

    $ ex = "grin"

    m "Y-Yeah. . . "

    show haruto pis

    "Haruto looks down and grits his teeth."

    "After a few seconds, he nods and looks her in the eyes."

    show haruto talk

    play audio "Heartbeat.mp3"

    har "[k]. Can we have sex?"

    show haruto 

    $ ex = "sur-talk"

    k "W-Wow~ Right out the gate, huh?"

    $ ex = "sur"

    show haruto talk

    har "I-I mean. You said so, right?"

    show haruto 

    $ ex = "neutral"

    "[k] blushes and glances at me."

    "Then she softly smiles and shakes her head."

    $ ex = "happytalk"

    k "L-Let's not go that far."
    
    if FirstSexHappened == False:
        k "I-I mean. . . We haven't really gone that far with anyone yet."
    else:
        k "I don't even know you that well, yet!"
    
    $ ex = "grin"

    show haruto talk

    har "O-Oh, really? "

    har "Then, uh. . . "

    har "F-Fine. Can I touch you, then?"

    show haruto 

    $ ex = "happytalk"

    k "Sure! As long as [m]'s fine with it."
    $ ex = "grin"

    play music sex

    if confidence >= 1:
        menu:
            "Go for it":
                m "Yeah. Go for it."
    elif lenience >= 2:
        m "Y-Yeah. It's fine. "
    
    $ ex = "happytalk"

    k "Okay. So? Where do you wanna touch?"

    $ ex = "grin"

    show haruto htalk

    har "Seriously?!?!"

    show haruto 

    $ ex = "smugtalk"

    k "I dunno why you're acting so surprised when you manhandled my tits last time."

    k "It's fine! I consent."
    $ ex = "smug"
    har ". . . "
    hide haruto
    hide kanade
    show har2 2-1
    with dissolve
    "Haruto gets close to her and puts his hands on her waist."

    k "Mmh. . . "

    "She blushes and smiles brightly."

    har "C-Can I kiss you?"

    show har2 2-7

    k "U-Um. . . "

    $ rngnumber = renpy.random.randint(1, 2)

    if AllowKiss and lenience >= 2:
        show har2 2-6
        "She looks over at me, a hint of worry on her face."

        "I just smile and nod at her."

        m "You can choose, [k]. I'll love it either way."

        k "O-Okay. . . "

        k "Um. . . "

        if rngnumber == 1:

            show har2 2-7
            
            k "S-Sorry, Haruto. I'm just not ready yet."

            jump NoKissHaruto1

        elif rngnumber == 2:
            
            $ lewdness += 10
            $ lewdness_counter += 10

            show har2 2-2

            k "As long as [m]'s okay with it then. . .  Sure."

            if FirstKissHappened:

                show har2 2-8

                k "But, t-this'll be my first kiss with another guy, right?"

                k "Even still, it's okay?"

                show har2 2-6

                m "Y-Yeah. . . "

                jump HarutoFirstKissDaBoysAgain1

            else:

                jump HarutoFirstKissDaBoysAgain1

        
    elif AllowKiss and confidence >= 1:

        show har2 2-6

        k "W-What do you think, [m]?"

        menu:
            "{color=#1659f5}It's okay.":

                $ lewdness += 10
                $ lewdness_counter += 10    

                m "Y-Yeah. It's fine."

                show har2 2-6

                k "R-Really?"

                m "Yeah. Only if you're okay with it."

            "Not yet.":

                m "N-Not yet. I'm not ready."

                show har2 2-8

                k  "Okay! If you aren't, then I'm not, too."

                show har2 2-2

                k "So that's a no, Haruto. Sorry."

                jump NoKissHaruto1
        
        if FirstKissHappened == False:

            show har2 2-8

            k "But, t-this'll be my first kiss with another guy, right?"

            k "Even still, it's okay?"

            show har2 2-6

            m "Y-Yeah. . . "

            jump HarutoFirstKissDaBoysAgain1

        else:

            jump HarutoFirstKissDaBoysAgain1

            show har2 2-4
            "♡♡"

        label HarutoFirstKissDaBoysAgain1:

        $ FirstKissHappened = True

        show har2 2-1

        har "A-Are you serious?"

        show har2 2-2

        k "I-If. . .  If he says it's okay, then we can."

        k "S-So, uh, you can kiss me if you want."

        show har2 2-1

        har "Holy shit. Let's do it."

        show har2 2-5

        k "Y-Yeah. . . "

        show har2 2-4

        "She looks at me as he comes closer to her."

        "And then. . . "

        play audio "Heartbeat.mp3"
        show har2 3 with dissolve

        "They kiss."        

        "Holy fuck. . . "

        k "M-Mmh, nh, mm, mmh"

        "My heart's racing so fast right now."

        "Her eyes are closed, fully embracing the kiss of another man in front of me."

        "I can see her trembling a bit, though. . .  She's probably still a bit nervous."

        k "Mmh~"

        "Their kisses resound throughout the room."

        "It's. . .  really, {i}really{/i} hot. . . "

        show har2 2-5 with dissolve

        "Eventually they separate. A string of saliva connects between their lips."

        k "H-Haa. . .  haaa. . . "

        k "K-Kisses are, mm, t-too good~♡"

        show har2 2-4

        k "H-How was that, [m]?"

        m "You're amazing, [k]."

        k "Mmmh~♡"

        show har2 2-2

        k "What about you, Haruto? Did you like it?"

        har ". . . "

        show har2 2-7

        k "U-Uh, hello?"

        har "W-Wha-? Sorry. I blanked out. . . "

        har "That was my first kiss. . . "

        k "O-Oh, really?"

        show har2 2-2

        k "I'm glad I was your first then~♡"

        show har2 2-1

        har "Seriously. . . "

        har "C-Can we continue, then?"

        show har2 2-2

        k "Sure~ Let's do it~"

        jump HarutoNoKissContinue

    elif AllowKiss == False:

        show har2 2-2

        k "Sorry, Haruto. That's off limits."

    label NoKissHaruto1:

    show har2 2-1

    har "For real?"

    show har2 2-2

    k "Yeah. . . "

    har "That's fine, I guess. . . "

    label HarutoNoKissContinue:

    hide har2 with dissolve

    "[k] leans back against a desk and breathes deeply."

    show har2 4-1 with dissolve

    "Haruto, filled with confidence, lifts my girlfriend up and sits her on the desk."

    k "O-Oh~ Hehe~♡"

    play audio "Heartbeat.mp3"

    "Haruto then gently lifts her skirt, and runs his fingers along her thighs."

    show har2 4-2

    k "Mmh~"

    har "Fuck. . . "

    har "You're so fuckin' hot, [k]. . . "

    show har2 4-1

    k "N-Nngh, t-thank you~"

    "He traces his fingers along her thighs."

    "His fingers dig into her soft, plump thighs."

    show har2 4-5

    k "Nnh, haa. . . ♡"

    "[k] moans at his touch."

    "He's delicate, careful. . . "

    "Almost as if he's had experience before."

    show har2 4-4

    k "Mmh. . . "

    har "H-Heh, what's up, [k]?"

    har "F-Feeling good?"

    show har2 4-3

    k "Y-Yeah, mmh~♡"

    show har2 4-5

    k "Haa, haa, I wasn't expecting, mh, this♡"

    k "Haa, haa, haa. . . "

    "Hearing my girlfriend pant like that without him doing much to her turns me on so much."

    show har2 4-3

    k "Y-Your fingers are really hot, Haruto. . . ♡"

    har "For real?!"

    show har2 4-5

    k "Mmh. . . "

    k "Haa, haa. . . "

    "Soon enough, he finally reaches for her panties."

    "She closes her eyes in anticipation, and he finally slips them off of her."

    show har2 4-6 with fastdissolve

    "As he does, a string of juice follows after. . . "

    har "H-Holy shit, [k]. . .  "

    show har2 4-7

    k "I-I said I'm always horny."

    k "Right, [m]?"

    "I nod at her."

    har "Man. . . ."

    har "Okay. . .  Here I go."

    show har2 4-8

    "Haruto brings his fingers to her pussy."

    "But he doesn't touch her."

    "Instead he barely touches her--Only around her lips."

    show har2 4-9

    k "Nngh, mmh. . .  "

    k "W-What're you doing, Haruto?"

    har "Doing what I know."

    "He keeps circling around her vagina, not touching it directly."

    show har2 4-10

    k "H-Haaa, haa, haa, mmnh♡♡"

    play audio "Heartbeat.mp3"

    "Hearing my girlfriend moan because another man is touching her. . .  {p}Is really hot."

    show har2 4-15

    $ renpy.pause(0.2)

    show har2 4-16

    "[k] glances at me and grins, probably knowing exactly how I'm feeling now."

    show har2 4-12

    "She rips her gaze from mine and looks down at his fingers, her eyes filled with lust."

    show har2 4-8

    k "G-God, what the heck, Haruto. . . "

    show har2 4-9

    k "Mmh, haa, haaa. . . ♡"

    "He continuously teases her, inching ever so closer to her pussy."

    show har2 4-11

    "[k] grits her teeth. Her hips start shaking, almost begging for him to go further."

    show har2 4-10

    play audio "Heartbeat.mp3"

    k "Haa, haa, H-Haruto. . . ♡"

    "My girlfriend's begging for another man to finger her. . . "

    show har2 4-8

    "She moans, breathing heavily."

    show har2 4-16

    "But for a split second, she looked at me and smiled."

    show har2 4-8

    "I don't know if she's playing it up or if she really wants him. . . "

    "But I'm horny nonetheless."

    "I think that's good enough. . . "

    k "H-Huh?"

    "Then, he pushes his fingers in."
    play audio "pen.ogg"
    play sound "wet.ogg" loop

    show har2 4-13

    k "Mmmh!!♡♡♡♡ Nngh, haa, mha~♡"

    show har2 4-10

    "She sighs and leans back."

    "With a forceful, yet gentle motion, he thrusts his fingers in her pussy."

    "The squelching of her wet vagina resounds in the room."

    show har2 4-8

    k "Haa, f-fuck, haa, haa♡♡♡"

    k "W-What is this? Why're you, nnh, so good?"

    k "J-Jeez, haa, haa~"

    har "Am I?"

    show har2 4-9

    k "Y-Yeah. . .  Haa, haa. . . "

    har "Looks like I've got talent, then."

    "He pushes his fingers deeper in and she moans."

    show har2 4-11

    k "F-Fuck, nngh~!♡"

    "In, out, in, out. . . "

    "Haruto's fingers penetrate her over and over again."

    show har2 4-12

    k "Shit♡♡♡God the way your hands move is, nnh, haa, so good~♡♡♡"

    har ". . . Take more then."

    "He speeds up."

    "My girlfriend trembles as Haruto slams his palm against her vagina."

    show har2 4-10

    k "Fuck, fuck♡♡♡"

    k "Haa, haa, haa H-Haruto, I-I-♡♡♡"

    play audio "Heartbeat.mp3"

    "[k] trembles and leans back more, her pussy repeatedly getting pounded."

    "And then, she shuts her eyes."

    play audio "coom.ogg"

    show har2 4-14

    k "Nngh~~!!! Haaa, haaa, haaa♡♡♡"

    stop sound

    "Holy shit. . . "

    "She just came."

    k "Haa, haa, haaa. . . "

    show har2 4-12

    har "Man. . .  You're {i}way{/i} too hot. . . "

    if AllowKiss and rngnumber == 2:

        "He leans in and puts his lips against hers."

        k "Mmh~!"

        "She pushes him back."
    
    else:         

        "He buries his head against her neck and starts kissing it."

        k "Hya-!"

        k "H-Hold on, Haurto, I-"

    hide har2
    $ ex = "hornytongue"
    show kanade outfit ex at right
    show haruto at left
    with dissolve

    "He stops and looks at her."

    $ ex = "horny"

    k "Haa, haa. . . "

    $ ex = "hornymc"

    show haruto talk

    har "S-Sorry. I got too into it."

    show haruto 

    $ ex = "horny"

    k "It's, mmh, fine. . . "

    k "I just wasn't expecting it. . .  "

    $ ex = "hornycetalk"

    k "Haaa, haaa. . . ♡"

    $ ex = "hornihtalk"

    k "But good job~"

    $ ex = "horngrin"

    "She grins at him."

    $ ex = "hornihtalk"

    k "That was really hot♡"

    $ ex = "horngrin"

    show haruto talk

    har "Fuck!"

    show haruto 

    $ ex = "sur"

    "Haruto twitches and grits his teeth."

    $ ex = "sur-talk"

    k "W-What happened?!"
    $ ex = "sur"

    har ". . . "

    show haruto talk

    har "I just. . .  came. . . "

    show haruto 

    $ ex = "horniom"

    k "O-Oh. Really?"

    $ ex = "horni"

    show haruto talk

    har "Fuck. . .  This is so embarrassing. . . "

    show haruto 

    $ ex = "hornihtalk"

    k "No, it's fine! Seriously! "

    k "It's nice that I can make you do that without even touching you, hehe~"

    $ ex = "horngrin"

    show haruto talk

    har "You're seriously hot, [k]."

    har "But uhh. . .  Sorry."

    show haruto 

    "He starts packing all of his stuff when [k] calls out to him."

    $ ex = "horniom"

    k "Hey. Seriously. You said you've never touched tits before, but it felt like you knew how to finger a girl."

    k "What's up with that?"

    $ ex = "horni"

    m "I'm curious about that, too. . . "

    show haruto talk

    har "Well, uh. . .  Actually. . . "

    har "Man, this is also embarrassing. . . "

    $ ex = "sur"

    har "I've fingered a girl before."

    har "But nothing else."

    show haruto 

    $ ex = "horni"

    "[k]/[m]" ". . . "

    $ ex = "sur-talk"
    show kanade at pop
    

    k "Oh! I know!"

    $ ex = "neutral"

    "Hmm? If she knows, then I have to as well."

    "Could it be. . . ?"

    $ ex = "happytalk"

    k "It's Risa isn't it?"

    $ ex = "grin"

    m "Oh. Yeah. That makes sense."

    show haruto talk

    har "Y-Yeah. . .  It was. . . "

    $ ex = "sur"

    har "She came on to me and asked me to finger her."

    har "And she showed me how to do it."

    $ ex = "oh"

    har "And she taught me well enough that she wanted to fuck."

    har "So, uh, we did. . . "

    har "We just never did stuff like kissing or any other touching. . . "

    $ ex = "talk"

    "[k]/[m]" "I see. . . "

    $ ex = "oh"

    har "Y-Yeah. Anyways! Sorry, I have to head home and, uh, change."

    show haruto htalk at pop

    har "THANK YOU FOR TODAY THOUGH. I LOOK FORWARD TO NEXT TIME!"

    $ ex = "happytalk"

    k "Y-Yeah! Thank you~"

    $ ex = "grin"

    hide haruto with moveoutleft
    show kanade at center with shortmove

    "With that, he leaves the room."

    $ ex = "kiss"

    "As soon as he does, [k] rushes to me, wraps her arms around me, and kisses me."

    k "Mmh~♡"

    $ ex = "hornihtalk"

    k "H-How was that, [m]?"

    $ ex = "horngrin"

    m "I love you, [k]."

    m "You're the best."

    $ ex = "hornyclosedgrit"

    k "Nngh~♡♡♡"

    $ ex = "hornihtalk"

    k "Let's have fun~♡"

    $ ex = "horngrin"

    stop music fadeout(5)

    m "Y-Yeah. Let's do it."

    "After that, [k] and I played with each other until our clothes were dry, and then we left the school for the afternoon."

    $ Haruto = 2

    "+[lewdness_counter] Lewdness"

    $ lewdness_counter = 0

    $ renpy.end_replay()

    jump decidenextday
