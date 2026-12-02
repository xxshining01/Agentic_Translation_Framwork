label TanakaFirst:
    if didfirstntrsforgallery == True:
        jump TanakaFirst1
        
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

    $ FirstTouchHappened = True

    scene bg classroom day 
    with fade
    play music nicevibe1

    if first_time_share_day_count_make_it_tuesday_only == False:

        $ first_time_share_day_count_make_it_tuesday_only = True
        $ day += 2
        $ day_total += 1
    
    else:
        $ day += 1
        $ day_total += 1

    show screen centeredbox(_("{color=#fff}Next Day, After School"))
    pause
    hide screen centeredbox


    "I-It's time. "

    "I don't know what exactly we're gonna do."

    "Will she have sex with him right away, or do other stuff?"

    "I wouldn't mind either way, but. . ."

    "I'm still nervous. . ."

    $ ex = "grin"

    show kanade outfit ex at center with moveinright

    "[k] stands up and walks towards me."

    $ ex = "happytalk"

    k "Let's go find Tanaka!"

    $ ex = "grin"

    m "Y-Yeah. . . Let's do it."

    scene bg school hallway day

    show kanade outfit ex at right 
    with fade
    "The two of us get up and exit our classroom. {p}Sure enough, he wasn't too far, waiting in the hallway leaning against the wall."

    "When he sees us, he lifts an eyebrow and nods."

    label TanakaFirst1:

    show tanaka htalk at left with moveinleft

    tan "Hey, what's up?"

    show tanaka
    $ ex = "happytalkce"

    k "Hi, Tanaka~"
    jump TanakaFirstReplay

    label TanakaFirstReplay:

    $ ex = "grin"

    show tanaka htalk

    tan "What, did you think about what I said before?"

    show tanaka

    if SchoolTutorialHappened:
        menu:
            "Nod":
                "I nod."
            "Not yet.":

                $ ex = "happytalkce"
                k "Nope~ Just sayin' hi!"
                $ ex = "grin"

                show tanaka talk

                tan "Right. Sure. Well, if you ever do, hit me up."
                
                hide tanaka with moveoutleft
                jump Hallway
    
    else:
        menu:
            "Nod":
                "I nod."

    $ ex = "smug"

    "[k] glances at me and grins."

    $ ex = "grin"

    "Then she looks back at Tanaka and nods."

    $ ex = "happytalk"

    k "Yup!"

    k "You asked me to tell you if I ever wanted to do \"something\" with you, right?"

    play audio "Heartbeat.mp3"

    k "Well, I'm here~!"

    $ ex = "grin"
    show tanaka talk

    tan ". . .Wait. What?"

    tan "You do know what I mean by \"something\", yeah?"

    show tanaka 

    k "Mhm."

    show tanaka talk

    tan ". . .Are you serious?"

    tan "You're not pranking me?"

    show tanaka
    $ ex = "happytalk"

    k "Nope."

    k "I mean, we'll do it only if you want to."

    $ ex = "grin"
    show tanaka talk

    tan "What the fuck, of course I do."

    show tanaka
    $ ex = "happytalk"

    k "Ah, but most important is if my boyfriend wants it."

    $ ex = "grin"

    "She looks at me and grins."

    $ ex = "happytalk"

    k "Sooo~? What do you think, [m]?"

    menu:
        "Let's do it":
            m "Let's do it. As long as you want to, of course."

    $ ex = "happytalkce"

    k "Yay~"

    $ ex = "grin"

    show tanaka talk

    tan "Seriously. . .?"

    show tanaka

    "I get why he's so confused."

    "But standing around here like this is only going to draw suspicion. "

    show tanaka talk

    tan "Let's head to one of the empty classrooms and talk more there."

    show tanaka
    $ ex = "happytalk"

    k "Ooh~! Good idea! Let's go, Tanaka."

    $ ex = "grin"

    "It's time. . ."

    scene bg classroom day 
    show kanade outfit ex at right
    show tanaka at left
    with fade

    play audio "HeartbeatMultiple.mp3"
    stop music fadeout(6)
    
    "My heart is pounding as soon as we enter the room."

    "We don't use these rooms on this side of the school anymore, and for some reason they're sound-proofed."

    "Tanaka has a pensive look, probably still questioning if this is real."

    "And in contrast to us, [k] is all smiles. . ."

    "Haaa, I can't help worrying. . ."

    "As soon as we walk in, we awkwardly face each other."

    "Tanaka crosses his arms and breaks the ice first."

    show tanaka talk

    tan "Hey, I'm gonna ask again."

    tan "Are you guys serious?"

    $ ex = "neutral"

    tan "Is there some shit going on that's forcing you? "

    tan "Or is this seriously a prank?"

    tan "'Cus you don't wanna see me if this is a prank. . ."

    show tanaka

    "Man. . . He looks a little scary now."

    "But [k] just nods at him."

    $ ex = "happytalk"

    k "This isn't a prank, Tanaka."

    k "Let's just say that [m] and I are trying new things."

    $ ex = "grin"

    show tanaka talk

    tan "And that \"new thing\" is asking other guys to do stuff to you?"

    show tanaka

    $ ex = "happytalkce"

    k "Yup~"

    $ ex = "neutral"

    show tanaka talk

    tan "Look, you see where I'm coming from, right?"

    tan "A girl as hot as you is coming onto me, with your {i}boyfriend{/i} right behind you."

    tan "That's gonna look weird, right?!"

    show tanaka

    m "I guess, so."

    $ ex = "happytalk"

    k "Yeah, I guess~ "

    k "So what? Do you want us to stop now?"

    $ ex = "neutral"

    show tanaka talk

    tan "N-No! I'm just triple checking."

    tan "I don't wanna get fucked for this later on."

    show tanaka

    $ ex = "happytalk"

    k "Don't worry~ [m] and I want this. And I don't wanna get you in trouble either."

    $ ex = "neutral"

    show tanaka talk

    tan "Alright, I get it. . ."

    tan "So, um. . ."

    tan "Does. . . Does Yuuji know about this?"

    show tanaka

    $ ex = "talk"

    k "Yuuji, huh? "

    $ ex = "sideeye"

    #change this when I get to him

    $ ex = "happytalk"

    k "Not yet."

    $ ex = "neutral"

    play audio "Heartbeat.mp3"

    "Yet. . ."

    "Even with just one word she can get me excited."

    "And she knows it too, considering how she's looking at me."

    "Tanaka must be feeling the same, as a slight smirk appears on his face."

    show tanaka htalk

    tan "'That so?"

    show tanaka

    "He stands in front of [k] and grins."

    show tanaka htalk

    tan "Y'know, he was {i}really{/i} proud back when you guys were dating."

    $ ex = "pensive"

    tan "He kept bragging about how he bagged the number one girl in town."

    show tanaka

    "He grabs her hand and pulls her away."

    $ ex = "neutral"

    "[k] yelps in surprise, but she smiles as he pushes her against the wall."

    if confidence >= 1:

        $ ex = "grin"

        m "H-Hey, man. . . Don't be too rough with her."

        show tanaka 

        "Tanaka doesn't say anything, but he eyes me with a wary look. Then he glances at [k]."

        $ ex = "happytalk"

        k "It's okay, [m]. I'll say something if he goes too far."

        k "Or you just let me know if you don't like it~"

        $ ex = "grin"

        m "S-Sure. . ."

        show tanaka talk

        tan "Fine. . . {p}But still."

        $ confidence += 1

    show tanaka talk

    tan "I've always hated how he acted."

    show tanaka htalk

    tan "I don't blame him, though. Anyone would act the same if you were their girlfriend."

    show tanaka 

    $ ex = "happytalk"

    k "[m] doesn't~"

    $ ex = "grin"

    show tanaka talk

    tan "Which is why I'm surprised you two're doin' this."

    tan "But still, Yuuji pissed me off a lot."

    show tanaka htalk

    tan "So maybe I can get a little revenge by playing around with you. . ."

    show tanaka

    m ". . ."

    "Tanaka reaches up to touch her body when-"

    "[k] grabs his arm and pushes it down."

    $ ex = "angrytalksmall"

    k "Hey."
    
    $ ex = "angry"

    "Her voice is cold."

    $ ex = "angrytalk"

    k "We can play around, but if you're going to do this for something stupid like \"revenge\", then I don't wanna do it with you."

    $ ex = "talk"

    k "We just wanna have fun."

    $ ex = "neutral"

    tan ". . ."

    show tanaka talk

    tan "Seriously, man. . .?"

    tan "Fine. "

    tan "Sorry."

    tan "But let me get this straight. You're fine if we go all the way?"

    show tanaka

    $ ex = "happytalkce"

    k "Mhm~ I am. "

    $ ex = "happytalk"

    k "What about you, [m]?"

    $ ex = "grin"

    menu:
        "I am":
            m "I am."

    show tanaka talk

    tan "I see."

    show tanaka htalk

    tan "If that's what you want, fine. Let's do it. There's no way I'm gonna fuck this chance up."

    tan "So? What're we gonna do? Fuck right now?"

    play audio "Heartbeat.mp3"

    show tanaka

    "My heart races."

    $ ex = "happytalk"

    k "Whaaat? Do you really wanna do it so soon?"

    if FirstSexHappened == False:

        k "B-Besides, I haven't had sex with anyone else yet. . ."

        $ ex = "neutral"

        show tanaka htalk

        tan "H-Holy shit, are you serious?! I can get a first time with you?!"

        show tanaka

        $ ex = "happytalk"

        k "Only if you behave!"
    
    $ ex = "grin"

    show tanaka talk

    tan "I guess you're right. I'd wanna savor all the time I can get with you."

    show tanaka

    "Tanaka pauses for a while before his eyes light up."

    show tanaka htalk

    tan "Ah! I know."

    show tanaka

    "He pulls [k] forward and walks around her."

    hide tanaka 
    hide kanade
    show tan1 hugbackhtalk
    with dissolve

    play music sex

    "Then. . . He wraps an arm around her waist and hugs her."

    "The sight of them being so close is exhilerating. . ."

    "[k] glances at me with a grin before looking up at him."

    show tan1 hugbackhtalkj

    k "And what are you planning to do?"

    show tan1 hugbackhtalk

    tan "I'm gonna touch you, okay?"

    "Hearing that made my dick twitch."

    "[k] inhales sharply, then nods."

    show tan1 hugbackhtalkj

    k "Y-Yeah. . ."

    if confidence >= 1:
        k "Is that okay, [m]?"

        menu:
            "Yeah":
                m "Yeah. . ."

    elif lenience >= 2:

        "She gives me a knowing look, and I nod at her."

    show tan1 hugbackmoan

    "Tanaka then hugs her tightly. . ."

    "Then leans down and smells her."

    show tan1 hugbackhtalk

    k "H-Hyaa~!"

    tan "Fuck, you smell so good."

    show tan1 hugbackhtalkj

    k "I-I, uh. . . T -Thank you~"

    "Then he kisses her neck."

    show tan1 hugecmm

    k "~~!!"

    m ". . ."

    "He keeps kissing her, making it louder and louder with each one."

    show tan1 hugecmoan

    k "M-Mmh, haa, haa~"

    "[k] breathes heavily."

    "And then, her knees buckle and she bends over."

    show tan1 hugechtalk

    k "T-Tanaka. . ."

    tan "What? Is this no good?"

    show tan1 hugbackhtalkj

    "[k] looks at me."

    m "I-It's fine if you wanna keep going, [k]. . ."

    show tan1 hugbackhtalk

    k "S-Sorry, haa, haaa, I-I just wasn't expecting this. . ."

    tan "Well, that's good. All of the girls I've been with said they loved when I did this."

    show tan1 hugbackhtalkj

    k "Mmh, haa, I-I can see why. . ."

    tan ". . .But who knows, Yuuji must've done something way more intense than this. . ."

    show tan1 hugbackhtalk

    k "H-Haaa, don't bring him up."

    tan "Fine, fine."

    "After kissing her one last time he smiles."

    hide tan1
    show tanaka htalk at left
    $ ex = "hornymc"
    show kanade outfit ex at right 
    with dissolve

    play audio "Heartbeat.mp3"

    tan "Hey, can I finger you?"

    show tanaka

    "W-Wha?"

    "He wants to touch her already?"

    "He's more experienced, so I guess he wants to do shit like this sooner. . ."

    "But still. . ."

    "[k] looks like she wants more. "

    "She's hunched over, her face fully red."

    "And she's panting while rubbing her legs together."

    "But she doesn't say anything."

    $ ex = "horngrin"

    "She just looks at me."

    menu:
        "Go ahead. . .":
            m "G-Go ahead."

    $ ex = "hornihtalk"

    k "O-Okay~"

    hide kanade
    hide tanaka
    show tan1 fingercm
    with dissolve

    play audio "Heartbeat.mp3"

    "Tanaka grins as he gently lifts [k]'s skirt. . ."

    show tan1 fingerhorny

    k "H-Haaa, haaa, mmmh. . ."

    play audio "Heartbeat.mp3"

    "He hasn't done anything yet, but [k] lets out gasps of air."

    tan "Black, huh? Pretty insane color to be walking around with."

    play audio "Heartbeat.mp3"

    "And then, without hesitation, puts his hand inside."

    show tan1 fingerecgrit

    "[k]'s knees tremble. "

    "!!!!"

    show tan1 fingerhorny

    k "H-Holy shit. . . Haa, haaa. . ."

    tan "I should be saying that, damn."

    tan "You're soaking."

    show tan1 fingerecmoan

    "It's true. I can see her stained panties from here. . ."

    tan "Am I that good, [k]?"

    show tan1 fingerhorny

    if FirstTouchHappened:
        k "Haa, haaa, haaa, i-it's just. . . I'm still not used to other guys touching me there. . ."
    
    else:
    
        k "Haa, haaa, haaa. . . I-It's just. . . Another guy hasn't touched me there in a long time. . ."

    show tan1 fingerlavmoan

    k "A-And even then. . ."

    show tan1 fingerlavgrin

    "[k], through her pleasure, grins at me."

    k "I-It's even better 'cause [m]'s watching♥"

    show tan1 fingerecmoan

    "Tanaka frowns. Then he kisses her neck again."

    show tan1 3-1

    play audio "pen.ogg"

    "And finally pushes his fingers in."

    "[k] grits her teeth."

    play sound "wet.ogg" loop

    show tan1 3-6

    k "Haa, haaa, haaa, mmh, mmmh. . ."

    k "S-Shit. . ."

    tan "But am I good?"

    show tan1 3-1

    k "Haa, haaa, y-yes~!"

    tan "Good."

    "Tanaka holds her tightly as he plays around with her pussy. "

    "His fingers move slowly and gently. Probably to give her as much pleasure as possible."

    show tan1 3-3

    "[k] closes her eyes and heaves. "

    k "Haa, haaa, haaaa~"

    "She holds onto his arm tightly, leaning onto him. It's almost as if she's melting into him. Already accepting him. Instead of me."

    show tan1 3-5

    k "Mmh, mm, ha, haaa. . . Y-Your fingers are so, mh, warm~"

    "The sounds of her wet pussy fill the room."

    tan "Damn, you're really fucking tight."

    play audio "Heartbeat.mp3"

    tan "It's like you're gonna cut my fingers off, haha."

    k "H-Haa, mmh"

    show tan1 3-1

    k "T-Tanaka, I-I'm. . ."

    tan "Yeah, I can tell. But you gotta say it."

    show tan1 3-2

    "[k] looks at me."

    if confidence >= 1:

        menu:
            "Tell him":
                m "Tell him."

    show tan1 3-1

    k "I-I'm gonna cum. . ."

    tan "That so? Try to hold back as much as you can."

    "Tanaka speeds up and pounds his fingers inside her."

    show tan1 3-6

    k "F-Fuck~! Haa, haa, haa. . ."

    k "O-Oh my god, [m]. . . I-I'm-!"

    show tan1 3-3

    "She grits her teeth and shuts her eyes."

    "She trembles in his arms and leans back."

    show tan1 3-7

    tan "H-Holy shit."

    stop sound

    "Tanaka takes his fingers out."

    "[k]'s juices completely cover his hand. He spreads his fingers and looks baffled."

    tan "Holy hell. . . Are you hyper-sensitive or something?"

    show tan1 3-8

    k "Haaa, haaaaa, I-I already told you why. . ."

    hide tan1
    $ ex = "horngrin"
    show kanade outfit ex at center
    with dissolve

    "[k] blinks and smiles at me."

    show kanade at right
    show tanaka talk at left with moveinleft

    $ ex = "horni"

    tan ". . .Damn."

    tan "I wasn't expecting that." 
    
    tan "I kinda wanted to go further, but you seem pretty tired, so we'll leave it at that today I guess."

    show kanade at center with shortmove

    "Tanaka puts his arm around her and helps her walk towards me."

    hide kanade with dissolve

    play audio "bedshove.mp3"

    "[k] hugs me and buries her head against my neck."

    show tanaka htalk 

    $ renpy.pause(1)    

    tan "Let's have more fun next time, [k]~"

    k "O-Okay~ "

    show tanaka

    "Tanaka gives me a questionable look."

    "I just nod to show him my thanks."

    hide tanaka with moveoutleft

    "He shrugs and walks out of the room."

    $ ex = "hornycemc"

    show kanade outfit ex at center with dissolve

    "[k] just leans against me, catching her breath."

    "Her skin is hot, and I can feel her sweat. . ."

    m "W-Was he good, [k]?"

    $ ex = "hornycetalk"

    k "H-Haaa, he was pretty good."

    "She sits up and holds my hand."

    $ ex = "horniom"

    k "It was his kisses that turned me on more than the fingering, honestly. . ."

    $ ex = "hornihtalk"

    k "I really get why other girls would love it."

    $ ex = "horngrin"

    m "W-What about his fingers?"

    $ ex = "kiss"

    "She giggles and kisses my cheek."

    $ ex = "hornihtalk"

    k "He's good. Really good."

    $ ex = "happytalk"

    k "Hey, you've never fingered me like that before~"

    $ ex = "smugtalk"

    k "You should fix that or I'll sneak away to meet him by myself~"

    $ ex = "smug"

    m "[k]. . ."

    $ ex = "happytalkce"

    k "Hehe~ But seriously, we should do it."

    $ ex = "hornihtalk"

    k "I bet I'd cum immediately if you do it for me."

    $ ex = "horngrin"

    m ". . .I'll try it out next time."

    m "But let's head home before someone finds us."

    stop music fadeout(6)

    $ ex = "happytalkce"

    k "Sure~!"

    "With that, the two of us left the school."
    #change this to next day, currently tanaka for testing purposes

    $ Tanaka = 1

    $ renpy.end_replay()

    jump FirstChecks
