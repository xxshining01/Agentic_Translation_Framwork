label TanakaFirstSex:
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
        "Had first sex?"
        menu:
            "Yes":
                $ FirstSexHappened = True
            "No":
                $ FirstSexHappened = False
    $ Tanaka += 1
    scene bg tan sexroom
    $ ex = "grin"
    $ outfit = "school"
    show kanade outfit ex at right
    show tanaka at left
    with fade

    play music sex

    "Tanaka led us down multiple streets and alleys until we finally came across an inconspicuous building."

    "Tanaka nonchalantly brought his keys out and opened it up, leading us to a hallway full of doors. Every single one of them were empty.."

    "After walking into one of them, Tanaka and [k] casually head over to the bed."
    
    play audio "HeartbeatMultiple.mp3"

    "I close the door behind me. "

    "I can barely feel my fingers."

    if FirstSexHappened == False:
        "This is the first time she's having sex with someone else."

        "Not even her old boyfriend went this far."

    "I gulp. My throat is like a desert."

    $ ex = "happytalk"

    k "This place is really nice, Tanaka."

    $ ex = "grin"

    show tanaka htalk

    tan "Isn't it? Some of the dudes at our school are stupidly fucking rich."

    tan "And they're horny bastards."

    show tanaka
    $ ex = "happytalk"

    k "Oh, huh? Never would've imagined."

    $ ex = "smugtalk"

    k "Maybe I can hook up with one of them to make some money~"

    $ ex = "smug"

    "She looks back and grins at me."

    m "I don't know about that, yet, [k]."

    $ ex = "happytalkce"

    k "Hehe, I know. I won't do anything you don't want me to."

    $ ex = "neutral"

    show tanaka talk

    tan "Tsk, you're so in love."

    hide tanaka with dissolve

    "He takes his shirt off, revealing impressive muscles despite his lean build."

    "Looking down at his abs, [k]'s face flushes red."

    $ ex = "hornihtalk"

    k "J-Jeez, Tanaka. I didn't know you worked out."

    $ ex = "horngrin"

    tan "It's just something I do. Doesn't hurt."

    tan "What? Do I look hot?"

    "[k] glances at me and offers me a slight smirk."

    $ ex = "hornihtalk"

    k "Mmh. . .  Kinda."

    $ ex = "horngrin"

    "She probably means it."

    tan ". . . "

    "Tanaka smirks and walks up to her."

    tan "You should speak up more, [k]. It's not fun when girls aren't really honest with me."

    $ ex = "horniom"

    k ". . . Y'know it's not sexy when you bring up other girls while I'm here."

    $ ex = "horni"

    "Tanaka shrugs."

    $ ex = "hornihtalk"

    k "B-But you're right. "

    k "Haa, seriously. You {i}are{/i} hot. I can't lie about that."

    $ ex = "horngrin"

    tan "But like, that's just a fact. "

    tan "Why don't you touch me?"

    "[k] looks to me for approval."
    
    if confidence >= 1:
        menu:
            "Do it.":
                m "Go ahead, [k]."
       
    elif lenience >= 2:
        m "You can do it if you want, [k]."

    show kanade at center with shortmove

    "She walks up to him and hesitantly rests her hand against his chest."

    m ". . . . ."

    $ ex = "horniom"

    k "Mmh. So hard."

    $ ex = "horni"

    "She traces her fingers down to his stomach. She's panting just a little bit."

    "But it's enough to tell she's already turned on."

    $ ex = "hornihtalk"

    k "Haa, w-wow. "

    $ ex = "horni"

    tan "Your boyfriend have this?"

    $ ex = "smugtalk"

    k "No. Not even close."

    $ ex = "smug"

    "As usual, she grins at me as she says that."

    $ ex = "hornihtalk"

    k "I can see why girls would love this."

    $ ex = "horni"

    "Her gaze moves over to his well-built arms."

    "My girlfriend lovingly touches another man's arms."

    $ ex = "hornihtalk"

    k "Mmh, so big~"

    $ ex = "horni"

    tan "Not as big as my dick tho."

    "He finally lifts his hand and pulls her in."

    hide kanade

    show tan4 1-1
    with dissolve

    play audio "Heartbeat.mp3"

    "She looks small in his arms. . .  Like they're actual lovers."

    "[k] looks up at him with a sweet smile."

    show tan4 1-2

    k "Hehe, you've gotten a lot more assertive now that we're here, Tanaka."

    show tan4 1-1

    tan "Of course I am. I get to fuck you today. "

    tan "Besides, you like this sorta thing, don't you?"

    tan "Girls like you are always weak to this."

    show tan4 1-2

    k "I'm not weak."

    show tan4 1-1

    tan "No. "

    tan "But you're submissive."

    "He lifts her chin and looks at her in the eyes."

    show tan4 1-3

    "[k] tries to maintain eye contact, but she looks away--at me."

    "I smile at her. "

    show tan4 1-1

    "She nods and turns back at him."

    show tan4 1-2

    k "If you think so why don't you show me."

    show tan4 1-1

    tan "Really? Okay then."

    tan "Strip for me."

    tan "Let me see you in your underwear."

    show tan4 1-3

    $ renpy.pause(1)

    show tan4 1-4

    k ". . . Is that okay, [m]?"

    show tan4 1-3

    m "Go ahead, [k]."

    hide tan4 with dissolve

    "She smiles at me and does as she's told."

    "She moves deliberately. Slowly."

    "The sound of her clothes rustling and her scent wafting around get the both of us really excited."

    "She unbuttons her shirt, revealing her bra."

    "Then she bends over to show him her cleavage while she takes her skirt off."

    "Then she bends all the way down to take her socks off."

    $ outfit = "uw"
    $ ex = "horngrin"

    show kanade outfit ex at center with dissolve

    "Now she stands in front of us in just her underwear."

    tan "God you're sexy."

    $ ex = "hornihtalk"

    k "Hehe, thank you~"

    $ ex = "horngrin"

        #tan "Let me kiss you."

        #k "Mmh. . . "

        #k "[m]?"

        #"G-Go ahead, [k]."

        #"My voice cracked when I said that. I didn't realize how dry my throat was."

    tan "Alright."

    tan "Get on your knees."

    k ". . . "

    "Hearing him say that is much different than when she does it on her own."

    hide kanade
    show tan4 2-1

    "[k] smiles and does as she's told."

    "Fuck. This is insane."

    "Tanaka unbuckles his belt and takes his pants and boxers off, almost impatiently."

    "His massive cock springs out just like before."

    "And [k] is just as surprised."

    show tan4 2-2

    k "Haa, shit. . . "

    show tan4 2-1

    "She shuts her legs together."

    tan "Nice, right? "

    show tan4 2-2

    k "Y-Yeah. {i}Really{/i} nice."

    show tan4 2-1

    tan "That so? Suck on it, then. "

    show tan4 2-3

    "She nervously looks at me."
    
    if confidence >= 1:
        menu:
            "Go ahead":
                m "Go ahead, [k]."
    elif lenience >= 2:
        m "I'm okay with it, [k]."

    show tan4 3-1 with dissolve

    "She smiles and wraps her fingers around his dick."

    "Tanaka lets out a brief groan."

    tan "Shit. I don't know how you do it, [k]. Your touch alone is almost enough to make me cum."

    show tan4 3-2

    k "Is that so?"

    k "That doesn't sound like what a submissive girl would do, hm?"

    show tan4 3-1

    k "Hehe~"

    tan "Heh, maybe not."

    show tan4 3-2

    k "Oh wow~ I didn't expect you to say that."

    k "Here, it's my turn. I'll give you a reward for owning up to that."

    show tan4 3-3

    "With a massive grin, my girlfriend opens her mouth."

    show tan4 3-4 with dissolve
    play sound "wet.ogg" loop

    "And swallows his cock."

    tan "Fuck. . . "

    k "Mmh, nnh. . . "

    show tan4 3-5

    "She shuts her eyes and slowly bobs her head back and forth."

    k "Mmh, naah, mmnb~"

    "She sound of her saliva covering his member fills the room."

    show tan4 3-4

    "Her beautiful body shivers as she savors his taste."

    "Tanaka puts a hand on her head and guides her to move faster."

    show tan4 3-5

    "[k] willingly follows him."

    "She starts jacking him off at the same time."

    tan "God damn. . .  You're way too good at this."

    show tan4 3-3 with dissolve

    k "Mmh, nnh, mha, aah, mmmf~"

    "Almost as if she was filled with new life, she moves faster."

    "She times her hands with her mouth to give him as much pleasure as possible."

    tan "Fucking hell. . . "

    k "MMmh, s-sho good~"

    "[k]. . . "

    stop sound

    tan "Fuck, fuck, stop. Let's fuck already. I'm not wasting a bust for this shit."

    hide tan4
    $ ex = "hornytongue"
    show kanade outfit ex at center
    with dissolve

    "[k] again takes his cock out. "

    if FirstSexHappened == False:
        $ ex = "horniom"
        k "Haa, haaa. . .  I-I. . . "
        "For a moment, [k] finally looks hesitant."

        $ ex = "horni"

        "Right. . .  This is our first time. . . "

        "Of course she'd feel some worry."

        k "[m]. . . ?"

        "[k] looks me dead in the eyes."

        "She wants to see what I want before we continue."

        "She wants to know how I feel before she acts."
        
        if confidence >= 1:

            menu:
                "It's fine, [k].":

                    m "It's fine, [k]. Don't worry."
        
        elif lenience >= 2:

            m "I'm okay with whatever you choose, [k]. . . "

        $ ex = "horni"

        ". . . "

        $ ex = "horngrin"

        "Without a word, she finally takes her underwear off."

        "Fuck. . . "
        $ outfit = "basebod"
        show kanade with dissolve
        

        "Another man is seeing my girlfriend's naked body for the first time."

    else:

        $ ex = "horny"
        k "Haaa, haaa. . ."

        "[k] grins at me and nods."

        k "[m]?"

        if confidence >= 1:
            menu:
                "Go ahead, [k].":
                    m "Go ahead, [k]."
        elif lenience >= 2:
            m "I'm okay with whatever you do, [k]. . ."

        $ ex = "hornihtalk"

        k "Hehe~ If you say so~"

        $ ex = "horngrin"

        "She takes her underwear off in an incredibly evocative way."

        "She's probably having fun showing off to me. . ."

        tan "Fuck."

        $ outfit = "basebod"

        "Right, this is Tanaka's first time seeing her nude. . ."
    
    $ ex = "hornihtalk"

    k "H-Hehe~ Like what you see?"

    $ ex = "horngrin"

    tan "No shit. You're sexier than- ah, shit. I won't say it. "

    tan "All I'll say is you're one of the sexiest chicks I've ever seen."
    hide kanade

    show tan4 4-1 
    with dissolve
    play audio "bedshove.mp3"

    "Emboldened by his compliments, she crawls on the bed and lies on her back."

    "As hard as he can be, Tanaka follows after her."

    "He grabs a condom from the night stand's drawer and puts it on his cock."

    "The bed creaks as he makes his way towards [k]."

    "Her breath gets heavier and heavier as he gets closer with his massive cock."

    play audio "Heartbeat.mp3"

    "Fuck man. . .  It's finally happening."

    "[k] purses her lips, looking Tanaka up and down."

    show tan4 4-2

    k "H-Hey, Tanaka. "

    show tan4 4-1

    tan "Yeah?"

    show tan4 4-2

    k "Do you mind if [m] comes closer? I-I'll feel more comfortable if he's nearby."

    show tan4 4-1

    tan "Really? Even after all that, you're not fully ready?"

    show tan4 4-2

    k "I can't help it! I'm still a little nervous."

    show tan4 4-3

    k "[m]. I'll feel better if you're here."

    m "Y-Yeah. "

    "I'd. . .  be content enough watching here. But if she needs me next to her, I'll do it."

    "I walk closer to the bed, and her fresh, wild scent is enough to drive me insane."

    "The air around us is hot. Intoxicating."

    show tan4 4-1

    tan "Fuck, you're dripping now. "

    tan "A shitton, too."

    k "Duh~ "

    show tan4 4-3

    "She smiles at me."

    m "R-Right. . . "

    show tan4 4-1

    tan "Tsk. Hey."

    show tan4 4-4 with dissolve

    "He reaches up and grabbed her tits."

    show tan4 4-5

    k "Mmmh~ H-Hey~"

    k "Nnh, haaa~"

    show tan4 4-4

    tan "Shit, man. . .  You're so soft."

    "Compared to before, he gently massages her breasts."

    "[k] winces a little at his touch, but I can tell she's {i}really{/i} liking it."

    tan "Heh, guess that was enough."

    tan "So? "

    tan "Are you ready?"

    show tan4 4-5

    k ". . . Y-Yeah."

    k "R-Right, [m]?"

    m "Y-Yeah."

    tan "Fuck yes."

    "Tanaka grins and grabs [k]'s ass to lift her up."

    show tan4 5-1 with dissolve

    k "W-Whoa!"

    show tan4 5-2

    "His fingers bury into her thighs and positions himself so they can fuck."

    "I can see [k]'s pussy absolutely dripping with liquids."

    show tan4 5-3

    k "Haa, haaa. . . "

    "He grabs his cock, and angles it so he can enter her."

    if FirstSexHappened == False:

        play sound "HeartbeatMultiple.mp3"

        ". . ."

        ". . . . ."

        ". . . . . . . ."

        stop sound

        show tan4 5-4

        k "W-Wait."

        "Despite how horny she looks, a hint of real doubt appears on her face."

        show tan4 5-5

        "She turns and looks towards me."

        "She looks. . .  a little worried."

        show tan4 5-6

        k "H-Hey, [m], this is. . .  this is okay right?"

        show tan4 5-5

        m "W-What do you mean?"

        show tan4 5-6

        k "Stupid! I-I just realized. I'm actually gonna have sex with someone else."

        k "I-I dunno. This is. . .  This is a lot, isn't it?"

        k "No, I mean. . . "

        k "You. . .  You won't be angry with me, right?"

        k "B-Because as soon as I say it's okay, Tanaka's gonna fuck me."

        k "He's actually gonna put it in. . . "

        k "I-I just wanna ask one last time."

        k "Are you really okay with this?"

        show tan4 5-5

        if confidence >= 1:
            menu:
                "Yes, [k].":
                    m ". . . Yeah, [k]. If I wanted to stop, I would've as soon as he touched you."

            m "It's just. . .  are {i}you{/i} okay with it? "

            m "We can quit now if you want. I won't ask you to force yourself if you're uncomfortable."
        
        elif lenience >= 2:

            m "I really am. But are {i}you{/i}?"

            m "Just let me know if you don't want to do this anymore."

        show tan4 5-5

        k ". . . . ."

        "She stares at me, not saying a word."

        "But then. . . "

        show tan4 5-7

        k "Mmh♡ ♡ ♡"

        "She shuts her eyes and bites her lip."

        show tan4 5-8

        k "God I love you♡"

        k "I'll do it."

        k "If it'll make you happy♡"

        show tan4 5-2

        "She turns back to Tanaka and grins."

        show tan4 5-1

        k "Sorry for making you wait, Tanaka~"

        show tan4 5-2

        tan "You two finally ready?"

        show tan4 5-1

        k "Y-Yeah~ Let's do it!"

        "[k] still sounds nervous, but she's powering through it."

        m "Same here."

        tan "Aight. "

        "Tanaka once again angles his dick at [k]'s entrance."
    
    show tan4 5-2

    "[k] bites her lip and reaches her hand out to me."

    "I take it and hold her tightly. "

    "She's asking me to reassure her. Let her know I'm not going anywhere."

    tan "Here I go, [k]."

    show tan4 5-1

    k "Y-Yeah."

    k "Fuck me, Tanaka~"

    show tan4 6-1 with fastdissolve
    play audio "pen.ogg"
    play sound "plap.ogg" loop
    play audio "HeartbeatMultiple.mp3"

    "Tanaka grabs her waist and shoves his cock straight in."

    show tan4 6-2

    k "Hyaa! Haa, haaa, haaa♡"

    tan "Oh, fuck."

    show tan4 6-1

    "[k] grits her teeth as Tanaka slowly pushes his massive member all the way inside."

    show tan4 6-2

    k "Haa, haaa, f-fuck♡ ♡ ♡"

    k "Ahh, shit, haa, haaa♡ ♡ ♡"

    "Someone else is inside her now. . . "

    tan "God damn, you're tight as shit!"

    k "Nnh, haa, haaa, haa♡"

    m "A-Are you okay, [k]?"

    show tan4 6-3

    "She blinks a bit and looks at me with a massive smile."

    show tan4 6-4

    k "Y-Yeah♡"

    k "I was just, haa, mmh, aah, not as ready as I thought♡"

    show tan4 6-5

    k "Ohhh, fuck, y-you're going so deep♡"

    tan "I'm not done yet."

    "Tanaka himself winces and finally buries his entire dick inside her."

    show tan4 6-2

    k "Haaa, haaa, {i}shit{/i}, haa, aah, oh my god♡"

    "[k] squeezes my hand tightly and clutches the bed sheets."

    "Tanaka leans down and presses a bit against her."

    show tan4 6-7

    "He grabs her tits and gently massages them."

    show tan4 6-6

    k "Mmmhh~♡"

    tan "Fuck you're so hot."

    "Tanaka slowly thrusts his hips. Her pussy squelched as he moved in and out."

    show tan4 6-10

    k "Haa, fuck, mmh, haa, haaa♡"

    k "Haaaaa, haa, haa~♡"

    k "Mmmh, ha, haaa. . . "

    show tan4 6-8

    "[k] glances at me."

    "Her face twists in pleasure and a little bit of guilt."

    m "H-How is it, [k]?"

    show tan4 6-9

    k "Haaa, haa, I-I don't know. . . "

    k "It's. . .  good."

    show tan4 6-12

    k "{i}Really{/i} good. . . "

    play audio "HeartbeatMultiple.mp3"

    "I gulp. "

    "My dick has never been as hard as it is now."

    show tan4 6-10

    "I might cum at any second, honestly."

    "This sight in front of me is beyond anything I could've imagined."

    "My girlfriend fucking another man right in front of me."

    m "[k]. . . "

    show tan4 6-9

    k "Y-Yeah?"

    m "I love you."

    show tan4 6-7

    k "♡ ♡ ♡ ♡ ♡ ♡"

    "Her body trembles uncontrollably."

    show tan4 6-14

    k "Mmmhh~!! Haa, haaa, haa, shit♡"

    tan "Fuck!"

    "He grits his teeth and stops for a moment."

    tan "Haa, shit, you just cum?"

    show tan4 6-12

    k "Haa, haaa, T-Tanaka~"

    k "C-C'mon~"

    show tan4 6-10

    "She lifts her hips and slowly pushes against him."

    "She trembles a bit as she awkwardly grinds against him."

    show tan4 6-12

    k "Fuck me already. Fuck me like your other girls~"

    show tan4 6-8

    "She grins at me."

    show tan4 6-9

    k "I-I don't care anymore♡!"

    show tan4 6-12

    k "Fuck me~♡"

    "In an instant, Tanaka thrusts once more. Deeper. Harder. "

    show tan4 6-15

    k "MMMMh~! Aah, aahn, mmh, nnh♡ ♡ ♡"

    "He rhythmically slams his hips against hers. "

    "[k]'s body turns insanely hot. Our connected hands are drenched in sweat."

    show tan4 6-13

    k "Aah, aahn, mmh, fuck~!!"

    "She lets out a sweet, erotic voice. A voice only I should hear."

    show tan4 6-10

    k "God you're so gooood, aah, aahn♡ ♡ ♡"

    "Tanaka massages her breasts again and this time, pinches her nipples."

    show tan4 6-14

    k "Mmh~!! T-Tanaka, haa, s-shit, t-that's-!"

    tan "Heh, looks like this also turns you on."

    "He gently plays with her nipples as he continues pounding into her."

    "The bed creaks every time he moves."

    show tan4 6-7

    k "Aaah, aahn, aahn, haa, mmh, nngnh♡♡"

    k "S-Shit, haa, s-slow down I-I'm. . . "

    "Tanaka grins and leans over. And he opens his mouth."

    show tan4 6-10

    k "H-Hyaa-!"

    "He starts sucking on her nipples."

    "[k] squeezes my hand so hard it starts feeling cold."

    "But I don't care."

    "I have to concentrate, otherwise I'll explode."

    show tan4 6-15

    "[k] trembles under his weight."

    "She leans her head back and heaves."

    k "Aah- haa, haa, T-Tanaka♡ ♡ ♡"

    "His tongue travels all over her breasts."

    show tan4 6-7

    "My girlfriend's nipples are covered in another man's saliva."

    tan "You taste great, [k]."

    show tan4 6-12

    k "Haa, haaa, d-don't say that~♡"

    k "Ohh, shit, haa♡"

    show tan4 6-10

    "Tanaka picks up his speed. He lifts her legs up a little to get a better angle to fuck her."

    show tan4 6-12

    k "Tanaka~♡ ♡ ♡"

    tan "I'm close as shit, [k]. I'll make you cum as many times as I can before that."

    show tan4 6-12

    k "H-Hehe~ Go ahead~ Mess me up♡"

    "Tanaka does as she asks."

    "He pulls back, and after a brief moment, penetrates her as deeply as he can."

    show tan4 6-15

    k "FUUUUCK~♡ ♡ ♡ ♡ ♡"

    "[k] shuts her eyes and gasps for air."

    k "Aah, aahn, ahn♡ T-Tanaka, Tanaka♡♡"

    "The way she calls his voice tears my heart apart."

    "Tanaka gets close to her face."

    show tan4 6-12

    k "Haa, haaa, aahn♡ ♡ ♡ W-What?♡"

    tan "Open your mouth."

    if AllowKiss:
        $ rngnumber = renpy.random.randint(1,2)

        if confidence >= 1:
            menu:
                "Do it, [k].":
                    m "Do it, [k]."
                "Don't do it, [k].":
                    m "Don't do it, [k]. . ."
                    jump tanfirstsexnokiss

        elif lenience >= 2 and rngnumber == 1:
            "She glances at me and grins."

        "She closes her eyes."

        show tan4 6-17 with fastdissolve

        "Tanaka grins and kisses her. Deeply and passionately."

        "Saliva drips down [k]'s chin as they embrace one another."

        k "MMmh, nnh, mm, ngh♡ ♡ ♡"

        "Their tongues dance and intertwine. "

        k "Mmmh, nhhh, haa, aahn, haa♡ ♡ ♡"

        if FirstKissHappened == False:

            k "T-That was my first kiss with another guy♡ ♡ ♡"

            "Oh shit. It was."

            tan "For real? Good."

            $ FirstKissHappened = True

        "Now fired up by their kiss, Tanaka goes all in and aggressively presses his body against [k]'s."
    
    elif AllowKiss == False or rngnumber == 2:
        label tanfirstsexnokiss:

        show tan4 6-10

        "[k] gasps, her face flushed."

        "It looks like she'll say yes."

        "Yet despite the pleasure, she smiles and shakes her head."

        show tan4 6-12

        k "K-Kissing's no good, Tanaka~"

        "Tanaka slams his hips into her again, making her face twist in ecstasy."

        tan "Are you sure about that?"

        k "Nnha, haa, haaa~ Y-Yes~"

        k "No kissing~"

        tan "Tch. Fine."

        "In retaliation for not letting him take her lips, Tanaka goes all in and aggressively presses his body against [k]'s."

    show tan4 6-15 with dissolve

    k "Aaah, s-shit, mmh, haa♡ ♡ ♡"

    "As he keeps going, [k]'s hand grips onto me tighter and tighter."

    "Her body is shaking. Her lips quivering."

    show tan4 6-13

    "The look in her eyes is filled with lust."

    "She's about to cum."

    show tan4 6-10

    k "T-Tanaka, I-I-"

    tan "Yeah, I'm cumming, too."

    show tan4 6-12

    k "Haaa, haa, s-shit, d-do it♡ Cum in me♡♡"

    "Despite the overwhelming pleasure, she grins at me after saying that."

    "He's wearing a condom. It's fine."

    ". . . But I can't help but imagine what it'd be like if he wasn't."

    tan "Shit."

    "Tanaka thrusts and thrusts inside her, accompanied by her deep moans."

    show tan4 6-15

    k "Mmnb, haa, haaa, haa, aah, aahn, ohh, fuck, haaa♡"

    tan "[k]-!"

    k "Haaa, haa, aah, ah, mmmh, nnh~!!"

    stop sound

    show tan4 6-7 with coom
    play audio "coom.ogg"

    "The both of them tremble. Tanaka twitches, his face twisting and scrounging up in bliss."

    show tan4 4-3 with dissolve

    "[k]'s eyes glaze over and she rests her head against the pillow, facing me."

    k "Haaaa, haaaaa, haaaa♡"

    k "So warm~♡"

    k "So {i}good{/i}♡"

    "Keep it together me."

    "Tanaka takes a few breaths himself."

    "They remain connected for a bit. Then, he grunts as he moves to take his cock out."

    "The condom is. . .  filled."

    "[k] blushes deeply as she sees how much she came."

    show tan4 4-2

    k "W-Wow~ All of that for me?"

    tan ". . . I've never cum like that before."

    "After tossing the condom, he scoffs."

    hide tan4 with dissolve

    tan "I'm fuckin' jealous. Seriously this time."

    tan "You get this shit every night, bro?"

    "I blink rapidly. My lips and throat are dry."
    $ ex = "hornihtalk"
    $ outfit = "basebod"
    show kanade outfit ex at center with dissolve

    k "He does~♡"

    $ ex = "horngrin"

    "Smiling mischieviously, she kisses Tanaka on the cheek."

    $ ex = "hornihtalk"

    k "And he's not as good as you~♡"

    $ ex = "horngrin"

    m "[k]-!"

    tan "Haa, shit. "

    tan "As much as I wanna fuck again, I can't."

    tan "I wasn't ready to get drained that easily."

    "After giving my girlfriend one last look over, he gets up and gets dressed again."

    $ ex = "horni"

    k "Mm. . . "

    "[k] looks a little disappointed to see him go."

    tan "Hit me up next time you're free. Please. This ain't gonna be the last time we're doin' this."

    $ ex = "hornihtalk"

    k "O-Okay~ Thanks Tanaka♡"

    k "That was really hot♡"

    $ ex = "horngrin"

    tan "Yeah."

    tan "See ya."

    "He nods and shuts the door behind him."

    $ renpy.end_replay()

    k "Haaaa. . . "

    k "MMh, haa, haaa. . . "

    "Even when Tanaka isn't here anymore, [k] catches her breath."

    if FirstSexHappened == False:
        
        
        jump FirstNTRSAftermath
    else:
        $ ex = "hornihtalk"

        k "H-Hehe~ Fuck me, [m]~"

        "I gulp."

        "I rip my clothes off, get on top of [k], and the two of us fuck like rabbits. . ."

        "Lost box of condoms."

        jump FirstChecks
