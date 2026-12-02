label Tanaka2:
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
    scene bg classroom day 
    show kanade outfit ex at right 
    show tanaka at left
    with fade
    $ Tanaka = 2
    

    stop music fadeout(6)

    $ lewdness += 30
    $ lewdness_counter = 30

    "My heart is pounding as soon as we enter the room."

    show tanaka htalk

    tan "Aight then. Let's have some more fun, okay?"

    show tanaka
    $ ex = "happytalk"

    k "Sure~ What do you want to do, Tanaka?"

    play audio "Heartbeat.mp3"

    show tanaka htalk

    $ ex = "neutral"

    tan "Frankly, I seriously want to fuck you. Like, now."

    show tanaka
    $ ex = "horniom"

    k "Ooh~ R-Really?"

    $ ex = "horni"
    show tanaka htalk

    tan "Yeah, but I want to savor this first."

    tan "So come here, [k]. I wanna feel you up again."

    show tanaka
    $ ex = "hornihtalk"

    k "M-Mhm. But you need to ask [m] first."

    $ ex = "horni"

    "Tanaka, almost uncaring, looks at me."

    show tanaka htalk

    tan "You good with that, [m]?"

    show tanaka

    if confidence >= 1:
        menu:
            "Yeah.":
                m "Yeah."

                m "Don't go too far, though. . . "

                show tanaka htalk

                tan "It's fine, it's fine~ I'll treat her well."
    elif lenience >= 2:

        m "Y-Yeah. . .  It's okay. . . "

        show tanaka htalk

        tan "Sweet. "

    tan "So? Now that we've got his permission. . . "

    play music sex

    hide tanaka
    hide kanade
    show tan2 1-4
    with dissolve

    "He takes her hand and pulls her in close."

    show tan2 1-1

    "She yelps, but willingly clings closer to him with a giggle."

    show tan2 1-3

    "[k] sneaks a glance at me as she does, knowing this is what I enjoy."

    tan "Hey. . .  Can I kiss you, [k]?"

    $ rngnumber = renpy.random.randint(1, 2)

    if AllowKiss == False:

        show tan2 1-4
        
        k "Sorry, Tanaka. We can't."

        show tan2 1-1

        tan "Why? "

        show tan2 1-4

        k "[m] and I agreed that we wouldn't go that far. So sorry. "

        show tan2 1-1

        label TanakaNoKiss1:

        tan "I see. Well, it was worth a try."

        tan "And I can ask about it later, after I make you cum."

        menu:
            "Tell him to chill out.":
                $ confidence += 1
                m "Hey man. . .  Chill out."

                show tan2 1-2

                k "♡♡♡"

                tan "Fine, fine, man, you guys are no fun."

                show tan2 1-4

                k "It's okay. You can say what you want~ It won't change anything."

                show tan2 1-5

                k "And we can always change our minds in the future. Right, [m]~?"

                m "Yeah. . .  But for now, no."

            "Let her respond.":

                show tan2 1-6

                k "Is that right? You think I'll love it sooo much I won't be able to think anymore?"

                m ". . . "

                tan "Pretty much yeah."

                show tan2 1-4

                k "Well I won't~ "

                show tan2 1-1

                "She leans in close to him and giggles."

                show tan2 1-4

                k "You can try, though~"

                tan "Shit, man. . . "

                jump TanakaContinue1
    else:
        show tan2 1-5

        k "[m]?"

        show tan2 1-2

        if confidence >= 1:
            menu:
                "{color=#1659f5}It's okay.":

                    m "Sure. . .  Go ahead."

                    show tan2 1-5

                    k "R-Really?"

                    show tan2 1-2

                    m "Yeah. Only if you want to of course."

                    if FirstKissHappened == False:
                        label Tanaka3FirstKiss:

                        show tan2 1-5

                        k "This'll be my first kiss with someone else, right?"

                        k "Even still, it's okay?"

                        show tan2 1-2

                        m "Y-Yeah. . . "

                        jump TanakaFirstKissDaBoys1


                "Not yet.":
                    m "Not yet. I'm not ready."

                    show tan2 1-5

                    k "Okay! If you aren't, then I'm not, too."

                    show tan2 1-4

                    k "You heard him, Tanaka. Sorry"

                    jump TanakaNoKiss1

        elif lenience >= 2:

            show tan2 1-2

            "She looks over at me, wondering what she should do."

            "I just smile and nod at her."

            m "I'm fine with whatever you choose, [k]."

            show tan2 1-5

            k "O-Okay. . . "

            show tan2 1-4

            k "Um. . . "

            if rngnumber == 1:
                
                k "S-Sorry, Tanaka. Not yet."
                jump TanakaNoKiss1
            
            if rngnumber == 2:

                show tan2 1-5
                
                k "As long as [m]'s okay with it then. . .  Sure."

                if FirstKissHappened == False:

                    show tan2 1-5

                    k "But, t-this'll be my first kiss with another guy, right?"

                    k "Even still, it's okay?"

                    show tan2 1-2

                    m "Y-Yeah. . . "
                else:
                    jump TanakaFirstKissDaBoys1

        label TanakaFirstKissDaBoys1:
        $ lewdness += 10
        $ lewdness_counter += 10
        $ FirstKiss = "Tanaka"
        $ FirstKissHappened = True

        show tan2 1-2

        k "♡♡"

        tan "Seriously?"

        show tan2 1-4

        k "If my boyfriend says we can. . .  Then. . .  Yeah."

        k "So we can. . .  w-we can kiss."

        tan "Let's do it then. Come here."

        "The two of them inch closer to each other, their lips barely touching now."

        show tan2 2-0 with dissolve

        "Then. . .  they kiss."

        "[k] shuts her eyes as Tanaka pulls her closer."

        k "Mmh~!"

        "Her knees get weak as she pushes into him, embracing his lips."

        k "Mmh, mmm, mmn~"

        "My girlfriend's soft lips. . .  Kisses usually saved for us. . .  Taken by another guy."

        k "Nnh, mmh, haa, mmm~"

        "She slowly starts rubbing against him. Pleasure must be assailing her at this point."

        show tan2 2-1

        "But. She opens her eyes. And she looks at me."

        "She looks happy. But more than anything, she wants to know if I'm happy."

        "I gulp and nod at her. This is insanely hot."

        "It looks like she wants to break away, but Tanaka's persistent and keeps them connected."

        show tan2 2-0

        k "Mngh~♡♡"
        $ ex = "horny"
        "He wraps an arm around her waist and kisses her deeply."

        "Her body trembles as they continue, but she can't do anything under his touch."
        hide tan2
        show kanade outfit ex at center
        with dissolve
        "Soon enough, he lets her go, his eyes burning with lust."

        "[k] pants and gasps for air. "

        
        k "Haa, haa, haaa. . . "

        k "T-Tanaka~ Take it easy next time~"

        $ ex = "horniom"

        tan ". . . I can't help it. Not with you."

        $ ex = "hornycetalk"

        k "Haaa, haaa. . . "

        m "W-Was that good, [k]?"

        $ ex = "horngrin"

        "She grins at me through her hazy eyes."

        $ ex = "hornihtalk"

        k "{i}Really{/i} good~♡"

        k "You're a great kisser, Tanaka~"

        $ ex = "horngrin"

        tan "I better be. I love making girls like you feel real good."

        $ ex = "hornihtalk"

        k "Well it worked~"

    label TanakaContinue1:

    hide kanade
    hide tan2
    with dissolve

    tan "Okay. Let's stop wasting time and let me touch you."

    k "M-Mhm. Okay."

    "Tanaka spins [k] around. He raises and opens his hands."

    show tan2 3-4 with dissolve

    "And then gropes [k] from behind."

    k "Mmh~"

    tan "Damn, [k]. Your tits are real nice."

    show tan2 3-7-1

    k "T-Thank you~"

    "He holds her closely, pushing into her from behind."

    show tan2 3-4

    k "Nnh, haa, haa~"

    $ FirstTouchHappened = True
    $ FirstExposeHappened = True

    "He massages her breasts a little roughly, but not too violent that it'd hurt."

    show tan2 3-5

    "No. The way he's doing it is turning her on more than anything."

    k "Nnh~ haa, haaa. . . "

    "Her erotic moans escape her lips. She's completely red, and sweat drips down her neck."

    show tan2 3-6

    "She winces under his movement. She wriggles as he keeps groping her."

    tan "What's up, [k]? Enjoying it?"

    show tan2 3-4

    k "Mmh, haa~"

    k "Y-Yeah. . .  You're really good, Tanaka~"

    m ". . . "

    tan "Am I now? It can be even better, y'know? "

    show tan2 3-5

    k "H-Hm? How?"

    ". . . She sounded excited when she said that."

    show tan2 3-9

    k "I-If you can make me feel even better than this, then do it~"

    show tan2 3-7-2

    "She glances at me and grins."

    k "I know my boyfriend wants me to feel really good~"

    "I just nod at her."

    tan "Aight. Let's do this then."

    "He stops rubbing her breasts and reaches for her buttons."

    show tan2 3-5

    "[k] looks down at his fingers as he takes her top off button by button."

    "She pants slightly as he keeps close contact with her."

    "Everything he's doing is in an effort to make her feel as good as possible."

    "It. . .  really looks like she wants him to keep going."

    "Eventually, he finally takes her shirt off."

    $ ex = "hornycemc"
    $ outfit = "skirtbra"

    hide tan2
    show kanade outfit ex at center 
    with dissolve

    "He does it for her, taking it off slowly and gently."

    "Another man. . .  Taking my girlfriend's clothes off. . . "

    $ ex = "hornyclosedgrit"

    k "Mmmh. . . "

    $ ex = "hornymc"

    "Her beautiful, sweaty skin glistens under the light."

    "She's also bright red, goosebumps lined along her arms."

    tan "Jesus, [k]. . . "

    tan "You're so fucking sexy. I can't believe I get to do this."

    $ ex = "hornihtalk"

    k "Nnngh~♡ T-Thank my boyfriend~ I'm doing this for him after all♡"

    $ ex = "hornymc"

    ". . . I love her."

    "Tanaka looks at me, and for the first time, nods with real approval."

    show tan2 4-1 with dissolve

    "He then returns to [k] and then proceeds to grope her over her black bra."

    show tan2 4-2

    k "Hya, mmh, nngh, haaa~"

    "Her breathing is more rugged. They're just a step closer from him touching her bare skin. . . "

    tan "Man. . .  Even touching you like this is better. . . "

    tan "I can't even imagine what it's like under this thing."

    show tan2 4-1

    k "Mmh, haa, haa♡"

    k "I-It'd be way better~ B-But we won't go that far today."

    show tan2 4-2

    k "I'm already feeling way too good. . . "

    tan "Is that so?"

    tan "Then can I finger you, too?"

    show tan2 4-6

    "[k] bites her lip and looks at me."
    if confidence >= 1:
            menu:
                "Let him do it.":
                    m "S-Sure. If you're okay with it, [k]."     
    elif lenience >= 2:
        m "I'm okay with what you want, [k]. . . "

        show tan2 4-8

        k "Haa, haa, I-I. . .  I want it."

        k "I-Is that okay?"

        show tan2 4-7

        "I nod at her."

        "With a bright smile, she looks back down."
    
    

    show tan2 4-1
    
    k "Haa, haaa, haa. . .  O-Okay~ Go ahead Tanaka."

    k "Finger me~♡"

    show tan2 4-2

    "Tanaka grits his teeth as he brings a hand down beneath her skirt and panties."

    show tan2 4-4

    "[k] bends over, mouth open gasping for air."

    k "F-Fuck~♡ Nngh, haa♡"

    tan "God, you're so hot, [k]!"

    tan "Who the fuck could ever resist you. . . "

    play audio "pen.ogg"

    "He fingers her pussy roughly. He grabs at her breast and digs his fingers into her soft flesh."

    show tan2 4-1

    play sound "wet.ogg" loop

    k "Oh my god~♡ H-haa. . .  T-Tanaka~♡"

    "Then. . .  He starts kissing her neck."

    show tan2 4-5

    k "Mmh~~!♡♡♡"

    k "Haa, haaa, haaa~♡♡"

    "The sounds of his kisses, her wet pussy, and the rustling of her bra coming loose turned me on beyond belief."

    show tan2 4-4

    "[k] trembles beneath his touch. She's struggling to stand, but Tanaka holds her firm in his arms."

    "She's. . .  not playing it up."

    "She's feeling pleasure from everything he's doing."

    show tan2 4-1

    k "Mmnh, T-Tanaka~ Haa, haa♡"

    tan "Y-Yeah? You like this shit, [k]?"

    show tan2 4-4

    k "Haa, haaaa~♡"

    "In the midst of her ecstasy. . . "

    "She looks at me in the eyes and grins."

    show tan2 4-7

    $ renpy.pause(0.5)

    show tan2 4-6

    k "I love it so much♡"

    ". . . She's still aware."

    "I love her."

    show tan2 4-5

    tan "Yeah? Good. Take this then."

    "He speeds everything up."

    "He runs his tongue along her neck and her shoulders. The squelching sounds of her pussy getting fingered intensify."

    show tan2 4-4

    "[k] groans and hangs her head. Her moans are deep and ecstatic. "

    k "T-Tanaka, h-holy shit~♡"

    k "[m], I-I. . . "

    menu:
        "{color=#1659f5}Tell her to cum":
            $ confidence += 1
            $ lewdness += 10
            $ lewdness_counter += 10

            show tan2 4-8

            m "Go ahead, [k]. . .  Cum."

            k "Mmnh~~!!♡♡♡"

            "At my words, [k] trembles and grabs onto Tanaka."

            show tan2 4-4

            k "F-Fuck, haaa, haaa♡♡♡"

            "I've. . .  never heard her gasp like that before."
            
        "Watch her cum":

            show tan2 4-3

            tan "You cumming, [k]? Go ahead. Let me hear you cum."

            k "Mmnh~~!!♡♡♡"

            "At his words, [k] trembles and grabs onto Tanaka."

            show tan2 4-4

            k "F-Fuck, haaa, haaa♡♡♡"

            "I've. . .  never heard her gasp like that before."
    
    show tan2 4-4

    "She twitches in his arms, basking in the afterglow of her ecstasy."

    show tan2 4-8

    "He gives her one final kiss on the neck, then brings her to me."

    stop sound
    $ ex = "hornyclosedgrit"
    hide tan2
    show kanade outfit ex at center 
    with dissolve

    

    "She collapses in my arms. She's. . .  insanely hot. Her skin is almost burning."

    m "D-Did you like that, [k]?"

    $ ex = "hornycetalk"

    k "Haa, haaa, haaa♡♡♡"
    
    $ ex = "horny"

    k "Y-Yeah~♡"

    $ ex = "kiss"

    "Despite that, she grabs my chin and kisses me."

    $ ex = "hornihtalk"

    k "Not as good as you though~♡"

    $ ex = "horngrin"

    m ". . . "

    m "I love you."

    $ ex = "hornyclosedgrit"

    k "Mmh~♡♡♡♡♡"

    $ ex = "hornycetalk"

    show tanaka talk behind kanade at left with dissolve

    tan "Tsk. . .  Even after all that, she's still all over you."

    $ ex = "hornycemc"

    tan "We'll see about that next time though. Right, [m]?"

    show tanaka 

    "The way he said my name was filled with less venom than before."

    m "Yeah. . .  You can try."

    show tanaka htalk

    tan "Yeah. Alright. Let's have more fun next time, 'kay [k]? "

    $ ex = "hornihtalk"

    k "Okay~ Thanks, Tanaka♡"

    hide tanaka with moveoutleft

    "Soon he leaves, and it's just the two of us in the room."

    $ ex = "hornycetalk"

    k "Haaaaaaaa. . . "

    "One long, big sigh."

    $ ex = "horniom"

    k "Fuck, he really {i}is{/i} good."

    $ ex = "horni"

    "She nuzzles her head against me."

    $ ex = "horniom"

    k "He made me cum twice there. Just by touching me."

    $ ex = "horni"

    m ". . . Have I ever done that?"

    $ ex = "horngrin"

    "She giggles and grins at me."

    $ ex = "hornihtalk"

    k "Who knows~"

    "Her smug expression suddenly shifts."

    $ ex = "calmtalk"

    k "Honestly no. Not like that."

    $ ex = "calm"

    m ". . . "

    $ ex = "calmtalk"

    k "But that's because I never let you~♡"

    k "You make me too horny, so I'd rather we just have sex instead, hehe♡"

    $ ex = "kiss"

    "I kiss her."

    $ ex = "grin"

    "Then I pick her shirt up and start putting it back on her."

    $ outfit = "school"

    show kanade outfit ex at center with dissolve

    $ ex = "happytalkce"

    k "Thanks, [m]~ "

    $ ex = "grince"

    m "I should be thanking you."

    m "Okay. Let's head out now. . . "

    $ ex = "happytalk"

    k "Let's go~"

    stop music fadeout(6)

    $ ex = "neutral"

    $ renpy.end_replay()

    "+[lewdness_counter] Lewdness"

    $ lewdness_counter = 0

    jump decidenextday
