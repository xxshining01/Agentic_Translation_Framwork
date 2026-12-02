label Tanaka3:
    $ Tanaka = 3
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

    $ lewdness += 30
    $ lewdness_counter = 30

    $ ex = "grin"
    scene bg classroom day
    show kanade outfit ex at right
    show tanaka at left 
    with fade

    m ". . . "

    stop music fadeout(6)

    "Just walking in here is spiking my heart rate."

    "My palms are sweaty imagining what could happen today. . . "

    $ ex = "happytalkce"

    k "Okay, we're here~"

    $ ex = "happytalk"

    k "What are we doing today, Tanaka?"

    $ ex = "grin"

    show tanaka htalk

    tan "Let's have a bit more fun."

    show tanaka

    $ ex = "smug"

    play music sex

    "He grins as he once again takes her hand and pulls her forward."

    "He wraps his arm around her waist and tugs her tightly against him."

    play sound "Heartbeat.mp3"

    hide tanaka
    hide kanade
    show tan3 1-1
    with dissolve

    "Her breasts gently press against his. She wraps an arm around his neck."

    show tan3 1-7

    k "Hehe~ What kind of fun?"

    show tan3 1-1

    tan "I wanna go a bit further today."

    show tan3 1-7

    k "Ohh~ Is that so~?"

    k "What do you have in mind?"

    show tan3 1-1

    "He grins and lifts her chin up. [k] blushes at his touch."

    show tan3 1-2

    "But she glances at me knowingly."

    show tan3 1-1

    "He lifts her hands up and kisses it."

    tan "I want these soft hands around my cock. What do you think about that?"

    show tan3 1-4

    k "Mm~"

    show tan3 1-5

    k "I don't mind. But it depends on [m]~"

    if confidence >= 1:
        menu:
            "It's okay":
                m "Go ahead, [k]."

    elif lenience >= 2:
            m "Y-Yeah. As long as you're okay with it."

    show tan3 1-3

    k "Yay~! Love you♡"

    show tan3 1-1

    m "Love you, too."

    tan "Tsk. Happy ass couple. . . "

    tan "Well, whatever."

    tan "So? You want to?"

    show tan3 1-8

    "Her blush deepens as she nods."

    tan "Ah, but I want to turn you on first. It'd make it way more fun for me, too."

    tan "It ain't worth it if the chick isn't turned on."

    tan "So let's take your shirt off so."

    show tan3 1-2

    if confidence >= 1:
        menu:
            "Do it":
                m "Go ahead, [k]."

    elif lenience >= 2:
        "I nod at her."

    show tan3 2-1 with dissolve

    "She nods. She twists her body and gently takes off her shirt."

    "It's. . .  a bit seductive in how she's doing it."

    "She's giving the both of us a show."

    "Soon enough, she takes her shirt off and puts it on a nearby table."

    show tan3 3-2 with dissolve

    k "How's this~"

    show tan3 3-1

    tan "Fuck, you're sexy. . . "

    show tan3 3-2

    k "More than any of your other girls?"

    show tan3 3-1

    tan "They were good but. . .  none as perfect as you."

    play audio "Heartbeat.mp3"

    "Man. . . "

    show tan3 3-2

    k "Thank you~"

    show tan3 4-1-2 with dissolve
    $ rngnumber = renpy.random.randint(1, 2)
    if AllowKiss:

        "Tanaka grins and brings her close again."

        tan "Let's kiss first."

        show tan3 4-1-3

        "[k] grins and, again, looks at me."

        if confidence >= 1:
            menu:
                "{color=#1659f5}Let him kiss her.":
                    m "It's okay."

                    show tan3 4-1-5

                    k "Is it really?"

                    if FirstKissHappened == False:
                        k "T-This'll be my first kiss, y'know?"
                        $ FirstKiss = "Tanaka"

                        m "I know. . ."

                        k "♡ ♡ ♡ ♡ ♡"

                    #if FirstKissHappened == False:
                        #jump Tanaka3FirstKiss
                    #else:
                        #jump Tanaka3Kiss1
                    label Tanaka3Kiss1:
                    
                    $ lewdness += 10
                    $ lewdness_counter += 10

                    show tan3 4-1-3

                    "There's. . .  a bit of happiness in her voice."

                    m "Yeah."

                    show tan3 4-1-2

                    "She grins and looks up at Tanaka."

                    show tan3 4-1-5

                    k "If he says it's okay, then let's do it Tanaka~"

                    show tan3 4-1-2

                    "He nods and places a hand against the small of her back."

                    "With one last tug, he brings her in."

                    show tan3 4-1-0 with dissolve

                    if FirstKissHappened:

                        "Emboldened after the last time, [k] giggles as she wraps her arms around his neck."

                        "And they kiss again."

                        "Once again, my girlfriend's lips are stolen from me. . . "
                    else:

                        "Tanaka aggressively tightens his grip on her, and [k] throws her arms around him and fully embraces his kiss."

                        "She looks. . . excited. Aroused. Was she looking forward to this. . .?"

                    "Seeing her being assertive is killing me, but I love it all the same."

                    k "Mmh~ Nnh, mmmn, hhn~♡"

                    "She pushes against him more and rubs her thighs together. "

                    show tan3 4-1-1

                    $ outfit = "skirtbra"

                    $ ex = "hornytongue"

                    "I see him try to push his tongue into her, but she breaks away from him."

                    hide tan3
                    show kanade outfit ex at center
                    with dissolve

                    k "Mmh, haa, haa, n-not yet. . .  I-I don't wanna go that far yet without asking. . . "

                    $ ex = "horny"

                    k "A-And even still, not here. . . "

                    $ ex = "hornymc"

                    tan "That so?"

                    tan "That's fine. But. . . "

                    jump TanakaContinue2

                "Not today.":

                    show tan3 4-1-2

                    m "Sorry, Tanaka, not today."

                    show tan3 4-1-2

                    tan "Why?"

                    "[k] hugs him to get his attention."

                    show tan3 4-1-5

                    k "Hey~ If he says no, then he says no."

                    k "You got that?"

                    show tan3 4-1-2

                    tan "S-Sure. . .  I get it."

                    tan "Instead, I'll feel you up, 'kay?"

                    show tan3 4-1-4

                    k "Okay~"

                    jump TanakaNotToday

        elif lenience >= 2:
            if rngnumber == 1:

                show tan3 4-1-5

                k "S-Sure~"

                show tan3 4-1-4

                k "That okay, [m]?"

                jump Tanaka3Kiss1
            
            if rngnumber == 2:

                show tan3 4-1-5
                k "I-I dunno. I don't want to today."

                show tan3 4-1-4

                k "I'm a little scared I'll get too horny~"

                show tan3 4-1-3


                "I. . . can't tell if she's serious."

                "But if she's saying no, then so be it."

                show tan3 4-1-2

                tan "For real. . .? Fine then. Instead, I'll feel you up, 'kay?"

                jump TanakaNotToday

    label TanakaNotToday:

    show tan3 4-1-5

    k "Mmh~"

    show tan3 4-1-2

    "She presses her breasts together and pushes against him."

    show tan3 4-1-5 

    k "Go ahead~ Touch all you want♡"

    show tan3 4-1 with fastdissolve

    "Tanaka grits his teeth, then grabs her tits."

    k "Hyaa♡"
    
    tan "Fuck, they're so soft."

    show tan3 4-5

    k "Nnh, mmh, haa~♡"      

    "He massages them roughly, moving them up and down, and circles around her nipples."

    show tan3 4-6

    k "T-Tanaka♡ Haa, haa~"

    tan "You feeling good from this already?"

    show tan3 4-5

    k "Y-Yeah~ Go easy on me♡"

    show tan3 4-1

    tan "Girls like you always say that shit but love it when we get rough."

    "But Tanaka glances at me."

    tan "But I'll do ya a favor and keep it chill."

    tan "I don't wanna fuck up here."

    show tan3 4-5

    k "Mmh, y-yeah~ "

    show tan3 4-6

    k "So fondle me as much as you want~"

    "He grins and continues to do so."

    show tan3 4-2

    "[k] buckles under his caresses. "

    "It looks like Tanaka eventually gets used to her breasts, as he starts touching her in different ways."

    show tan3 4-1

    k "Nh, mmh, haa, haa~"

    k "T-Tanaka~"

    label TanakaContinue2:

    $ ex = "hornytongue"
    $ outfit = "skirtbra"

    hide tan3 
    show kanade outfit ex at center 
    with fastdissolve

    tan "I guess that was already enough to make you wet, huh?"

    "He reaches down her skirt and brushes his fingers against her panties."

    $ ex = "hornyclosedgrit"

    k "Mmh~♡♡♡"

    tan "Soaking wet already."

    $ ex = "hornygrit"

    tan "God you're so hot."

    $ ex = "hornymc"

    k "Mmmh~"

    tan "Okay. Let's not waste anymore time."

    play audio "Heartbeat.mp3"

    tan "Take my cock out and jack me off, [k]."

    m ". . ."

    $ ex = "hornihtalk"

    k "Hehe~ Is that a nice way to ask?"

    $ ex = "horngrin"

    "Despite how horny she was, she refused to let him take full control. . . "

    tan ". . . Please."

    $ ex = "horni"

    "She looks at me, implicitly asking if it's okay."

    if confidence >= 1:
        menu:
            "Do it, [k].":
                m "Do it, [k]."
    elif lenience >= 2:
        "I-It's okay, [k]. . ."

    $ ex = "hornihtalk"

    k "Okay, Tanaka~"

    hide kanade
    show tan3 5-1
    with fastdissolve

    "She giggles and kneels down in front of him"

    "She lifts her delicate fingers and unbuckles his belt."

    "The noise of the metal and leather slipping off of his pants is enough to get me excited."

    "Then, she carefully pulls his pants down."

    "Only his boxers remain."

    "And. . .  the outline of his dick is very clear."

    show tan3 5-2
    play audio "Heartbeat.mp3"

    "[k] gulps as she looks at it."

    "And then, in a careful motion. . .  she pulls them down as well."

    show tan3 6-1 with dissolve

    "His cock springs out, nearly hitting her in the face."

    "He's. . .  massive."

    "I'm decently sized, but his is almost a couple inches bigger than mine. . . "

    "[k] pants as she looks at it. And I can see her gulp."

    show tan3 6-2

    "She closes her legs together."

    "Is that really enough, [k]. . . ?"

    "Seeing a cock bigger than mine is enough to get you horny?"

    "But even with a cock bigger than mine in front of her. . . "

    show tan3 6-5

    "She looks at me and smiles."

    "I can see it in her eyes."

    "She's happy that she can do this, but she's happier that I'm enjoying it."

    show tan3 6-3

    tan "So?"

    "He gets both of our attention."

    tan "What do you think?"

    show tan3 6-4

    k "It's. . .  really nice."

    show tan3 6-3

    "Her voice is dripping with lust."

    show tan3 6-6

    play audio "Heartbeat.mp3"

    k "It's much bigger than my boyfriend's~"

    show tan3 6-5

    tan "For real?"

    m "[k]. . . "

    show tan3 6-6

    k "Oh you know I'm not kidding. But I love yours most of all~♡"

    show tan3 6-5

    "She looks back at Tanaka's dick and smiles."

    show tan3 6-4

    k "I-I'm gonna start now, 'kay?"

    tan ". . . Sure."

    "[k] grins at me as she lifts her hands up."

    show tan3 7-1 with dissolve

    play sound "wet.ogg" loop

    "And wraps her fingers around his girthy cock."

    "Tanaka doesn't respond, but he's just staring down at [k]."

    show tan3 7-6

    k "Mm, nnh. . . "

    show tan3 7-4

    k "Y-You're pretty big, Tanaka~"

    show tan3 7-5

    play audio "Heartbeat.mp3"

    "Shit. . . "

    tan "I am aren't I?"

    show tan3 7-4

    k "Y-Yeah. . .  So big and so warm. . . ♡"

    show tan3 7-1

    k "Haa, haa~"

    "Then, she starts moving her hand."

    "Tanaka lets out a small groan as her fingers pleasure his dick."

    show tan3 7-5

    k "Mm, mmh, nn~"

    "She puts a lot of force into her movement, since his is. . .  so big."

    "Her voice leaks out despite him not doing anything to her."

    "The mere presence of his member being in front of her is enough."

    show tan3 7-1

    "She brings a hand down to her pussy and. . .  starts touching herself."

    show tan3 7-11 with fastdissolve

    play audio "Heartbeat.mp3"

    k "Haa, haa, haaa~"

    m  "Holy shit, [k]. . . "

    k "Haa, haa, s-sorry, haaa~"

    "The sounds of her hand gently rubbing his dick echo around the room. . . "

    show tan3 7-1 with fastdissolve

    tan "You're pretty good, [k]."

    show tan3 7-4

    k "A-Am I? Haa. . . "

    tan "Yeah. . .  Did other guys teach you how to do this?"
    
    show tan3 7-2

    k "Mmh~ Do you really want to know?"

    show tan3 7-3

    "She glances at me for a second, too."

    tan ". . . "

    "He looks between me and [k]."

    tan "On second thought. . .  No. . . "

    "I don't know what he's thinking. . . "

    "But. . .  it wasn't me."

    "It must've been Yuuji. . . "

    "[k] knows what I'm thinking because her grin is as big as ever."

    tan "Shit, though. . .  I've always dreamed of this."

    show tan3 7-4

    k "Really~? Even though you've had other girls?"

    tan "You heard me before. No other girl is like you."

    tan "And the fact that your hand's wrapped around my cock right now is still unbelievable."

    show tan3 7-1

    k "Mmh~ Y-You're holding up pretty well, huh?"

    tan "I'm actually really holding back right now."

    show tan3 7-4

    k "R-Really?"

    tan "Can't help it. It's you."

    show tan3 7-2

    k "Mmh~ Y-You hear that, [m]?"

    m "I did. . . "

    k "Haa, haaa. . . "

    "Her fingers in her pussy speed up as she jacks him off faster."

    show tan3 7-6

    k "Haa, s-shit. . .  Honestly this is turning me on really badly~"

    k "S-So I gotta jack you off before I do anything more♡"

    tan "Damn, for real?"

    show tan3 7-2

    "[k] winks at me as she says that."

    tan "I should hold back more then, huh?"

    k "Hehe~ "

    show tan3 7-4

    k "Don't push your luck♡"

    "Her grasp on Tanaka's dick tightens and suddenly she moves like an expert."

    stop sound

    show tan3 7-4 with coom
    play audio "coom.ogg"

    show tan3 7-7
    tan "Holy shit!"    

    show tan3 7-9
    
    "In an instant, Tanaka cums."    

    "He bends over as the cum shoots out all over [k]."

    show tan3 7-10

    k "Mmmh~♡ Haa, haaa♡♡"

    "She raises the fingers she was using to masturbate and lifts it up."

    k "Haa, haaa♡"

    tan "Fuck, [k]. . . "

    if confidence >= 1:
        menu:
            "{color=#1659f5}Tell her to lick the cum and suck him clean.":
                m "Hey, [k]. . .  If you want, you can clean him up with your mouth. . . "

                k "I-Is that really okay?"

                m "Yeah. If you're okay with it."

                k "Mmh~♡"

                label Tanaka3CumClean:

                $ lewdness += 10
                $ lewdness_counter += 10

                "She smiles as she opens her mouth and seductively licks her lips."

                "Then, as if she's done it many times before, she laps up the semen all over her."

                "She grabs at drops with her fingers and inspects it, spreading it between her fingers."

                m "Shit, [k]. . . "

                show tan3 8-1 with dissolve

                "She puts it in her mouth and moans."

                k "Tanaka~"

                "She moves forward, opens her mouth, and takes his cock in."

                m ". . . . ."

                "He stoicly looks down on her, probably doing everything in his power to hold back cumming again."

                show tan3 8-2

                "She closes her eyes and starts licking his member cleanly."

                k "Mmh, aaahn~"

                "Her lips circle around his dick, going over every vein and bump."

                "This is fucking insane."

                show tan3 8-3

                k "Haa, haa, haaa ♡♡♡"

                "After finishing, she just sits there, Tanaka's cock still inside her mouth."

                tan ". . . . ."

                m "[k]. . . "

                "Hearing my voice, she simply nods and stands up."
                $ ex = "horniom"
                hide tan3
                show kanade outfit ex at center 
                with dissolve

                

                k "S-Sorry. Got a bit into it there, hehe~"

                $ ex = "hornihtalk"

                k "But that's what you wanted right, [m]?"

                $ ex = "horngrin"

                m "Yeah. . .  I love you."

                $ ex = "hornihtalk"

                k "Mmhn~♡ I love you, too~"

                $ ex = "horni"

                tan "Fucking couple. . . "

                tan "Tsk. Whatever. That was hot as shit."

                tan "I won't hold back next time, aight, [k]? 'Cause next time, we're fucking."

                $ ex = "horniom"

                k "S-Sure. . . "

                $ ex = "horni"

                "She looks at me expectantly."

                play audio "Heartbeat.mp3"

                "My heart jumps in my throat."

                m "O-Oh, um. . .  If you want to."

                jump Tanaka3Continue

            "Tell her to clean him with tissues":

                m "Let's just clean you up with tissues."
                $ ex = "hornihtalk"
                hide tan3
                show kanade outfit ex at center
                with dissolve

                k "Okay~"

                label Tanaka3TissueClean:

                $ ex = "horngrin"

                "I break out a packet of tissues and hand it to the both of them."

                $ ex = "hornihtalk"

                k "Mmh. . .  Y-You let a lot out, Tanaka"

                $ ex = "horngrin"

                tan "Of course there is. That wasn't even my best load."

                $ ex = "horniom"

                k "R-Really?"
                $ ex = "horni"
                tan "Well, uh. . .  Hmm. . . "

                tan "You'll see next time."

                tan "Because next time, I won't hold back. We're fucking."

                $ ex = "horniom"

                k "O-Oh! Um. . . "

                $ ex = "hornihtalk"

                k "Is that okay, [m]?"

                $ ex = "horngrin"

                m "Y-Yeah. . .  If you really want to."

                jump Tanaka3Continue
    
    elif lenience >= 2:

        tan ". . . Suck me off and clean me, [k]. . . "

        "Her eyebrows raise and she looks at me."

        m "W-Well. . .  I'm okay with whatever you want to do, [k]. . . "

        if rngnumber == 1:

            k "Then. . .  I'm gonna clean him up okay? With my mouth♡"

            m "!!"

            m "S-Sure."

            jump Tanaka3CumClean

        elif rngnumber == 2:
            k "I-I'll just clean up with tissues."

            m "Okay. . .  Sounds good."

            jump Tanaka3TissueClean

    label Tanaka3Continue:

    m "But we should be ready before we do it."

    m "B-Because. . .  I won't hold back either when you do."

    $ ex = "hornihtalk"

    k "Hehe~♡ Sure."

    k "Is that okay, Tanaka?"

    $ ex = "horngrin"

    tan "Sure. Get ready all you want."

    "Tanaka lifts his pants back up, gives the two of us a nod, and then leaves."

    play audio "Heartbeat.mp3"

    $ ex = "hornihtalk"

    k "Bye Tanaka~"

    $ ex = "horni"

    "[k] sits there on the ground, taking in a few deep breaths."

    $ renpy.pause(1)

    "Eventually, she stands up and pushes me against a desk."

    "I can feel how sweaty she is. Her skin is hot. . . "

    "[k]/[m]" ". . . "

    $ ex = "hornycetalk"

    k "[m]."

    $ ex = "hornycemc"

    m "I-I know."

    m "Was his cock really that good?"

    k ". . ."

    $ ex = "hornycetalk"
    
    extend "Yes."

    $ ex = "horniom"

    k "It reminds me of Yuuji's. . . "

    k "I wasn't expecting to be so turned on by being near a dick. . . "

    k "Ah, but don't get me wrong."

    $ ex = "hornihtalk"

    k "Yours is still the best♡"

    $ ex = "horni"

    m ". . . Are you telling the truth?"

    $ ex = "hornihtalk"

    k "Duh. I don't like lying."

    $ ex = "horngrin"

    m "T-Thanks. . . "

    $ ex = "horniom"

    k "So, uhh, anyway."

    $ ex = "hornihtalk"

    k "Let's fuck."

    stop music fadeout(6)

    $ ex = "horngrin"

    "After that, [k] had her way with me and was finally satisfied just before school closed down. . . "

    "+[lewdness_counter] Lewdness"

    $ outfit = "school"

    $ lewdness_counter = 0

    $ FirstKissHappened = True

    $ renpy.end_replay()

    jump decidenextday