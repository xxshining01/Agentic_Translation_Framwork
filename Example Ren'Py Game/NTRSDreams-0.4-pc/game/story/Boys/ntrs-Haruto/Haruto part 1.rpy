label HarutoFirst:
    hide screen HarutoButton
    
    if didfirstntrsforgallery == True:
        jump HarutoFirst1
    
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

    show kanade outfit ex at right with moveinright

    "[k] stands up and walks towards me."

    $ ex = "happytalkce"

    k "Let's go get Haruto!"

    $ ex = "grin"

    "Y-Yeah. . . Let's do it."

    "I get up and follow [k] as we walk across the classroom to our classmate leaning against the blackboard."

    "He was trying not to notice us, but. . . it was obvious."

    "He made a deal out of seeming uninterested, but as soon as we got close, his eyes lit up."

    show haruto htalk at left with moveinleft
    
    label HarutoFirst1:

    if HarutoFirstTimeTransitionClassroom:
        show haruto htalk at left with dissolve
    

    har "Yo, [k]!! We've got cleanup duty today. What do you say? You ready?"

    show haruto

    $ ex = "neutral"

    "[k] looks at me, expecting me to respond for her. As if saying it's my responsibility if we start this. . ."

    if SchoolTutorialHappened:
        menu:
            "Let's do it.":
                m "Go ahead, [k]."
            "Not yet.":

                $ ex = "happytalkce"
                k "Not yet, 'kay~"
                $ ex = "grin"
                show haruto talk
                har "O-Okay, sure."
                hide haruto with moveoutleft
                jump Classroom
    
    else:
        menu:
            "Let's do it.":
                m "Go ahead, [k]."

    $ ex = "happytalkce"
        
    k "Okay~! Let's do this!"

    $ ex = "grin"

    show haruto

    "She sure sounds gung-ho about this. . ."

    $ ex = "happytalk"

    k "What do we have to do today?"

    $ ex = "grin"

    show haruto htalk

    har "We gotta mop up the floor and clean the cabinets."

    har "Big pain in the ass, but we should be able to do it quickly."

    show haruto
    $ ex = "happytalkce"

    k "Sweet!"

    $ ex = "grin"

    "[k] turns to me smiling."

    $ ex = "happytalk"

    k "[m], you'll wait for me here, won't you?"

    $ ex = "grin"

    "She winks."

    m "Sure. I can help out if you need, too."

    $ ex = "happytalk"

    k "Hear that? Let's do it, Haruto~!"

    $ ex = "grin"

    show haruto pis

    "Haruto glares at me for a second before nodding at her."

    show haruto

    "Soon enough, people start leaving the classroom so that we can begin."

    $ ex = "happytalk"

    k "Alright. How do we get started?"

    $ ex = "neutral"

    show haruto htalk

    har "There's a mop bucket in the the closet over there."

    har "Obviously there isn't any water in it, so we gotta fill it."

    show haruto

    $ ex = "talk"

    k "Ooh, okay. Closest sink we've got is in the bathroom, right?"

    $ ex = "neutral"

    "Haruto nods, but looks awkwardly between the two of us. \nHe looks almost expectant."

    $ ex = "smug"

    "I take a glance at [k], and find she's already looking at me."

    play audio "Heartbeat.mp3"

    "And she's grinning. {p}Looks like she's got something planned."

    $ ex = "grin"

    menu: 
        "I'll get the water.":
            m "I guess I can go get the water."
    
    "For a split moment, Haruto grins and pumps his fist."

    $ ex = "happytalkce"
    
    k "Wow~ Look at my boyfriend being such a big and strong guy~"

    $ ex = "grin"

    m "Yeah, yeah, whatever, just make sure you guys clean up well."

    "I walk past the two of them to get the bucket, and take note of Haruto's ecstatic look."

    stop music fadeout(5)

    play audio "Heartbeat.mp3"

    "Right. I'm. . . about to leave my girlfriend alone with another guy."

    "And she's planning something. \nWhat's she going to do?"

    play audio "Heartbeat.mp3"

    "My heart's really pounding now that I'm thinking about it."

    scene bg school hallway day with fade

    "It took a couple minutes for the bucket to fill up. And it's {i}really{/i} full."

    "I carefully walk down the empty hall, and walk up to our classroom door."

    "Before I walk in, I hear the two of them talking."

    har "{i}N-No seriously. I've been into you for a long ass time.{/i}"

    play audio "Heartbeat.mp3"

    "! ! !"

    k "{i}Really? Why?{/i}"

    har "{i}I-I mean, you're super hot, right? And you're always nice, even to guys like me.{/i}"

    k "{i}Guys like you? What do you mean?{/i}"

    har "{i}I-I mean, I'm not like Tanaka or Yuuji. Only those popular dudes could talk to someone like you.{/i}"

    k "{i}Aw, but we're talking now!{/i}"

    k "{i}No need to worry about stupid shit like that.{/i}"

    har "{i}I-I mean. . . Sure. Yeah. You're right.{/i}"

    "Okay. . . Nothing seems to have happened yet."

    "But he took the chance to confess while I was gone, huh."

    "What a guy. . ."

    scene bg classroom day 
    $ ex = "neutral"
    show kanade outfit ex at right
    show haruto at left
    with fade

    "It's been nearly an hour since we've started cleaning."

    "We're all pretty sweaty."

    "[k]'s been mopping up the floor while Haruto and I were cleaning out the lockers."

    "Eventually, [k] props herself against the mop and groans."

    $ ex = "sadbigsigh"

    k "Whewww~ Why do they leave it to just two people to clean this whole place up?"

    show haruto talk

    har "They like bullying us, obviously."

    $ ex = "neutral"

    har "Damn teachers think they can do everything. . ."

    $ ex = "talk"

    show haruto

    k "I guess. . ."

    $ ex = "neutral"

    hide kanade with dissolve

    "[k] grunts and pushes against her broom, scraping it on the ground. She slumps her shoulders and looks up at us."

    $ ex = "talk"

    k "Haruto, help me out with this!"

    $ ex = "neutral"

    hide haruto with dissolve

    "She calls him over to help with a dark spot on the ground."

    har "Sure. . ."

    "Haruto does as he's told, and I can see an expectant look in his eyes."

    $ ex = "talk"

    k "Look, it's super stuck. Can't get it out at all."

    $ ex = "neutral"

    har "Yeah it is."

    har "Aight, lemme show you how it's-"

    "He stopped talking all of a sudden. What happened?"

    $ ex = "smugtalk"

    k "Hmmm? What's wrong, Haruto?"

    har "W-Wha, y-you, I. . . Your-!"

    k "Hm? What's going on?"

    "Haruto's completely stunned."

    play audio "Heartbeat.mp3"

    ". . .Did she already start?"

    "I walk by and. . ."

    show har1 boobaleangrin with dissolve

    "She'd unbuttoned her shirt to reveal her cleavage."

    m "[k]. . ."

    "She turns more towards Haruto and smiles at him."

    show har1 boobalean

    k "Hm? What's wrong?"

    show har1 boobaleangrin

    har "I-I, um. . . "

    har "Nothing! Absolutely nothing!"

    show har1 boobaleansmugtalk

    k "Really? If you're honest, you might get something good in return~♡"

    show har1 boobaleansmug

    "Shit. . . I'm hard."

    har "What the fuck does that mean. . .?!?!"

    show har1 boobaleansmugtalk

    k "Exactly what it means~"

    show har1 boobalean

    k "So? What's wrong? Why'd you stop talking?"

    show har1 boobaleangrin

    har "I-I. . ."

    "He gives me a quick glance before bringing his eyes back to my girlfriend's tits."

    har "Y-Your breasts. . . I-I can see them."

    show har1 boobalean

    k "Silly. They aren't {i}out{/i}. It's just my cleavage."

    k "See?"

    show har1 cleavagegrin with dissolve

    "She leans in, revealing more of herself to him."

    "Haruto's practically salivating."

    har "W-What's going on, [k]?"

    show har1 cleavage 

    k "Hm? I'm just getting comfortable."

    k "Unless you don't want me to. I guess I can look nice until I get home with my sweet boyfriend~♡"

    show har1 cleavagegrin

    har ". . .! "

    har "N-No! It's fine."

    har "Get as comfortable as you'd like!"

    show har1 cleavage

    k "Hehe~ Sure thing."

    hide har1
    show kanade outfit ex at center
    with dissolve

    k "Thanks for being so honest, Haruto~"

    $ ex = "grin"

    har "Y-Yeah! Aight, let's clean this shit up!"

    $ ex = "grince"

    "Haruto, now pumped up, raises his fists up in the air to cheer."

    $ ex = "grin"

    "But as he does so. . ."

    $ ex = "sur"

    har "O-Oh, shit!"

    "An extra bucket of water we had on a desk tips over."

    "Haruto reaches over to catch it, but then he slips and spills."

    play audio "splash.mp3"

    hide kanade
    show har1 wetsur
    with dissolve

    ". . .All over [k]."

    play audio "HeartbeatMultiple.mp3"

    "[k] stands there, her shirt completely wet."

    "And see-through. . ."

    har "H-Holy fuck. . ."

    show har1 wettalk

    har "A-Ah, no! Sorry, [k]! I didn't mean to."

    "[k] blinks a couple times."

    show har1 wethtalk

    k "O-Oh, no it's fine! That just surprised me. . ."

    show har1 wetgrin

    "She looks down and laughs."

    show har1 wethtalk

    k "Aw, now I gotta wash my clothes when I get home~"

    show har1 wetsmug

    "[k] looks at me with a smug grin."

    if confidence >= 1:

        menu:
            "Show off to him":
                "I nod to her, telling her to use the situation."

    elif lenience >= 2:
        "[k] points at her breasts and looks at Haruto."

    show har1 wetsmugtalk

    k "Aww, Haruto, look what you did~"

    show har1 wetsmug

    har "S-Seriously, my bad!!"

    "Despite what he's saying, his eyes are glued to her exposed bra."

    show har1 wethtalk

    k "Aw, it's okay. It was just a mistake."

    show har1 wetgrin

    k ". . ."

    show har1 wethtalk

    k "But you're looking a bit too much, don't you think?"

    show har1 wetgrin

    har "Y-Yeah? I-I am! So?! I said you're hot and I meant it!"

    show har1 wetsmug

    k "Hehe~"

    show har1 wetsmugtalk

    play audio "HeartbeatMultiple.mp3"

    k "Do you like what you see?"

    show har1 wetsmug

    har "!!!!!"

    m ". . ."

    har "I-I do, but-"

    "He glances at me."

    "I try my best to keep a straight face."

    show har1 wethtalk

    k "Hey, I'm asking you a question. Yes or no?"

    show har1 wetgrin

    har "Y-Yeah, I do! Fuck, [k]. . ."

    show har1 wethtalk

    k "Aww, that's sweet."

    play music sex

    show har1 wetgrin

    "She looks at me."

    if confidence >= 1:
        menu:
            "Go further":
                m "Go ahead, [k]."

    elif lenience >= 2:
        "Then looks back at Haruto."

    "[k] lifts her hands up, then starts rubbing her own breasts."

    har "W-Wha?"

    show har1 wetsmugtalk

    k "What do you think, Haruto?"

    k "Do you want to touch them?"

    show har1 wetgrin

    har ". . ."

    har "!!!!!"

    har "A-Are you for real?!"

    show har1 wethtalk

    k "Yup~ Super real."

    show har1 wetgrin

    har "W-Wait, no, no, what about [m]! Y-You can't be doing that in front of him, right?!"

    show har1 wethtalk

    k "What do you think, [m]?"

    show har1 wetgrin

    if confidence >= 1:
        menu: 
            "You heard me.":
                m "You heard me. I asked you to do it."

    elif lenience >= 2:
        m "Y-Yeah. It's fine."

    show har1 wethtalk

    k "See? It's okay~"

    show har1 wetgrin

    har "B-But. . ."

    har "W-What's going on here?"

    show har1 wethtalk

    k "Well~ Let's just say [m] and I are experimenting."

    k "He kinda gets off at seeing me do stuff like this."

    k "So, if you want to~"

    show har1 wetsmugtalk
    play audio "Heartbeat.mp3"

    k "You can touch me♥"

    show har1 wetgrin

    har "O-Of course I want to-!"

    har "Are you really okay with it?!"
    show har1 wethtalk

    k "I said so, didn't I?"

    k "C'mon~ I'm all open for you~♡"

    har "Fuck!!!"

    show har1 grab mm with dissolve

    k "Hya~!"

    "He runs behind her, presses against her, and, with a bit of hesitation. . ."

    "Gropes her breasts."

    show har1 grab lahgrin

    har "H-Holy shit. . .!"

    if FirstTouchHappened == False:
        
        "F-Finally. . . Another man's touching my girlfriend."

        $ FirstTouchHappened = True
        

    "My heart's racing so fast right now."

    show har1 grab lamo

    k "H-Haa, haa~"

    "Haruto's almost violent in the way he touches her, but [k] looks back at him and says,"

    show har1 grab lahtalk

    k "Mmm~ H-Hey, you don't have to grab so tightly."

    k "I'm not going anywhere~"

    show har1 grab lahgrin

    har "S-Sorry. . . It's just. . . You're way too fucking hot, [k]. . ."
    
    show har1 grab lahtalk

    k "T-Thank you~"

    show har1 grab lahgrin

    "Haruto remains silent as he massages her breasts."

    "He breathes heavily and leans into her, pressing his body against hers."

    show har1 grab lahmoan

    "[k] trembles slightly as they touch."

    show har1 grab lamo

    k "H-haaa, mmnh, mmmh~"

    "Her gaze flickers and loses focus."

    k "Nngh, mmh, haa, haaa. . ."

    show har1 grab mm

    "She closes her eyes and takes deep breaths."

    k "Haa. . . Haaa, mmmh. . ."

    show har1 grab lahmoan

    k "Mmm, y-you're pretty good, Haruto~"

    show har1 grab lagrit

    m "Holy fuck. . ."

    show har1 grab lahtalk

    k "Ooh, I-I can feel you poking me from behind."

    show har1 grab lagrit

    har "I-I can't help it-!"

    show har1 grab lavhtalk

    k "W-What about you, [m]? Enjoying the view?"

    show har1 grab lavgrin

    m "Y-Yeah. . . You're doing great, [k]."

    k "♡♡♡"

    show har1 grab lamo

    "She eventually starts rubbing her legs together."

    "Then, she starts panting more. I catch her nearly touching herself, but she holds herself back."

    show har1 grab moan

    "The fact that my girlfriend is getting off to someone else touching her is. . . way too sexy."

    "Haruto keeps moving his hands, slowly getting more into it as time goes on."

    show har1 grab lahtalk

    k "H-hehe~ You've gotten softer with me, Haruto."

    k "You like them that much?"

    show har1 grab lamo

    har "I've never touched real tits before."

    har "And yours are so fucking soft. . ."

    har "They fit in my hands perfectly."

    har "I-I might nut right away."

    show har1 grab lahtalk

    k "T-That's no good~ Keep it together, Haruto, or we won't ever continue again."

    show har1 grab lagrit

    har "Tsk, I'll try!!"

    "Haruto speeds up a little bit."

    show har1 grab grit

    "[k] flinches for a second, her face flushed red."

    show har1 grab moan

    k "H-Haa, haa, j-just like that~"

    "He's trying to make her cum with just his hands."

    "And. . . she's feeling it."

    k "Nnngh, mmh, haa, haaa~"

    show har1 grab lamo

    har "[k]. . . I-I can't take it anymore. C-Can we do more!?"

    show har1 grab lahgrin

    "She glances back at him and grins."

    show har1 grab lahtalk

    k "Mmmh~ N-Not yet~ Pull yourself together a little more and maybe next time we can have fun with your friend here."

    show har1 grab lahgrin

    "She reaches out and touches his cock through his clothes."

    "Holy fuck."

    har "A-Ahhh!!!"

    hide har1
    $ ex = "sur"
    show kanade outfit ex at center
    with dissolve

    "He lets go, bends over and twitches."

    "H-He came at just her touch."

    $ ex = "sur-mo"

    k "O-Oh, shit, sorry, Haruto! I didn't mean to do that."

    $ ex = "sur"

    show kanade at right with shortmove
    show haruto talk at left with moveinleft

    har "N-No, it's fine!"

    har "That just proves I'm weak. I'll train myself until next time so I can hold out longer!!"

    show haruto

    $ ex = "happytalk"

    k "O-Oh, wow~ Do your best."

    $ ex = "neutral"

    show haruto talk

    har ". . .But I gotta go home and change. I've never done this before. . ."

    show haruto

    $ ex = "happytalk"

    k "S-Sure."

    $ ex = "neutral"

    show haruto htalk

    har "Thank you very much!!!!"

    show haruto

    $ ex = "happytalk"

    k "Thank {i}you{/i}~ I look forward to next time."

    $ ex = "grin"

    hide haruto with moveoutleft

    har "Next time!!! Yes! Absolutely!"

    "With that, Haruto dashes out of the room."

    show kanade at center with shortmove

    $ outfit = "skirtbra"

    $ ex = "sadbigsigh"

    "[k] sighs and takes her shirt off."

    k "H-Haaa. . ."

    $ ex = "pensive"

    m "A-Are you okay?"

    $ ex = "happytalk"

    k "Y-Yeah. . . I wasn't expecting him to be that good~"

    $ ex = "grin"

    m "!!!"

    m "R-Really?"

    $ ex = "talk"

    k "It could've been 'cus my shirt was making him cold, but his hands were really hot."

    $ ex = "grin"

    "I take my own shirt off and give it to her."

    $ ex = "talk"

    k "A-Are you sure, [m]?"

    $ ex = "pensive"

    m "It sounds hot, but I don't want you walking around without a shirt."

    $ ex = "happytalk"

    k "Mm, thank you~"

    k "S-So? How was it?"

    $ ex = "neutral"

    m ". . .Really good."

    m "I'm still hard."

    $ ex = "happytalk"

    k "R-Really?"

    $ ex = "grin"

    m "I-I don't know what he'll be like when gets to have sex with you."
    $ ex = "happytalk"

    k "He might be a beast~"

    stop music fadeout(5)

    $ ex = "grin"

    "I gulp."

    $ ex = "happytalk"

    k "Next time's gonna be fun~"

    $ ex = "smugtalk"

    k "But, for now. . ."

    k "Let's do something ourselves~"

    $ ex = "grin"

    m "Y-Yeah. . ."

    "After that, [k] and I played with each other until our clothes were dry, and then we left the school for the afternoon."

    $ outfit = "school"

    $ Haruto = 1

    $ renpy.end_replay()

    jump FirstChecks
