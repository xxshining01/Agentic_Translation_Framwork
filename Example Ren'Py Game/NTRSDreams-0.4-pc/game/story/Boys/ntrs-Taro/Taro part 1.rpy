label TaroFirst:
    if didfirstntrsforgallery == True:
        jump TaroFirst1
        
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

    show kanade outfit ex at center with moveinright

    "[k] stands up and walks towards me."

    $ ex = "happytalk"

    k "Let's go find Taro!"

    $ ex = "neutral"

    m "Y-Yeah. . . Let's do it."

    "Taro's not in our class so we have to go out and find him."

    "I get up and lead [k] out of the room."

    scene bg school hallway day 
    show kanade outfit ex at center 
    with fade

    "We didn't know exactly where he was, but we suddenly found him standing outside of our classroom."

    $ ex = "talk"

    k "Taro?"

    show kanade at right with shortmove
    show taro htalk at left with moveinleft

    $ ex = "neutral"

    tar "O-Oh, hello you two."

    show taro

    $ ex = "happytalk"

    k "What're ya doin' out here?"

    $ ex = "neutral"

    show taro htalk

    tar "Well, I just wanted to be prepared if you ever wanted to do a session."

    tar "How about it? Are you free?"
    
    show taro

    "[k] looks at me, telling me that I have to give permission."

    menu:
        "Let's do it.":
            m "Let's do it."

    label TaroFirst1:

   
    $ ex = "happytalkce"

    k "You heard 'im!"

    $ ex = "happytalk"

    k "Ah! Right. Is it okay if my boyfriend comes, too?"

    $ ex = "grin"

    show taro talk

    tar "O-Oh. So [m]'s your boyfriend?"
    
    show taro htalk
    
    extend " That should be fine."

    show taro

    $ ex = "happytalkce"

    k "Yay~! Okay, let's go!"

    $ ex = "happytalk"

    k "I kinda suck at staying focused, so let's head to one of our empty rooms, okay?"

    $ ex = "grin"

    "Ah, right. For some reason our school has a bunch of empty rooms. And they tend to be soundproof for some reason."

    show taro talk

    tar "I see. That would be for the best. Let's head over then."

    show taro

    "[k] nods happily and casually leads us a bit away from our usual classroom."

    "A couple people glance at us, but the carefree way [k] walks should tell them nothing's wrong."

    scene bg classroom day with fade

    "Before I knew it, we finally ended up in an empty room."

    "It's pretty desolate, save for just a couple of desks and the blackboard. \nAll the windows are boarded up as well."

    ". . .Perfect for what we were going to do."

    k "Okaaay~! Finally some peace and quiet!"

    "[k] throws her bag down on the floor and stretches, arms lifted up high."

    "As she does so. . ."

    show taro1 stretchclosed with dissolve

    k "Nnnngh~~ Aaaaah, feels so good~!"

    "She stretches a bit too far, revealing her midriff"

    ". . .She's hot."

    "But more importantly, I look at Taro."

    play audio "Heartbeat.mp3"

    "He's completely glued to her stomach."

    k "Mmmm~!"

    show taro1 stretch

    "She opens one of her eyes slightly and winks at me."

    "She's fully aware of what she's doing."

    k "Ahhh, okay!"

    hide taro1
    $ ex = "smug"
    show kanade outfit ex at right
    show taro at left

    with dissolve

    "She finally puts her arms down and looks at him."

    "She grins, knowing Taro was completley enraputed by her little tease."

    "She looks at me with a proud look."

    "I simply give her a nod."

    $ ex = "happytalk"

    k "So?"

    $ ex = "neutral"

    show taro talk

    tar "W-Wha?!"

    show taro

    "He jumps in surprise."

    $ ex = "happytalk"

    k "How do we start, Taro?"

    $ ex = "grin"

    show taro talk

    tar "O-Oh, uh, right. . .!"

    tar "L-Let's move to this desk here."

    show taro 

    "We move towards the middle of the classroom."

    "After rummaging through his bag, he puts down a book, some paper, and pens on a desk."

    "Then he grabs a bunch of chairs and gathers them around it."

    show taro talk

    tar "S-Studying like this will be more effective, I promise."

    show taro

    $ ex = "happytalkce"

    k "Okay. Sounds good."

    $ ex = "grin"

    "[k] takes her seat in front of the desk, while Taro and I sit at her side."

    show taro talk

    tar "Let's begin, then."

    show taro

    $ ex = "talk"

    "Taro started to ask [k] about her academic career. Her strengths, weaknesses, and all of that."

    $ ex = "pensive"

    "Once he got the idea, he went all out on his teaching."

    $ ex = "talk"

    show kanade at pop

    "Surprisingly, [k] was completely focused the entire time."

    $ ex = "pensive"

    "That was unexpected, but I'm glad she's getting something out of it."

    "I wouldn't want her to fail, either."

    scene bg classroom day
    show taro at left
    show kanade outfit ex at right
    with fade

    centered "{color=#fff}Thirty minutes later"

    show taro talk

    tar "Okay, let's take a break."

    show taro 

    $ ex = "sadbigsigh"

    "[k] plants her face against the desk."

    k "Bleehh, y-you turn into a demon when you start tutoring."

    $ ex = "pout"

    show taro talk

    tar "O-Oh, I'm sorry. It's just. . . I find teaching really enjoyable."

    tar "And it's one of the few things I'm confident in."

    $ ex = "sur"

    tar "I-I mean, I would never have a chance with a girl as pretty as you anyway, so I might as well focus on what I'm good at."

    show taro

    hide taro
    hide kanade
    show taro1 sit lookawaytalk
    with dissolve

    k "You think I'm pretty?"

    show taro1 sit lookawaygrin

    tar ". . ."

    tar "!!!!!"

    tar "I-I'm sorry! I didn't mean to say that out loud!"

    if confidence >= 1:

        show taro1 sit lavgrin
        "At this point, [k] gives me an expectant look."

        menu:
            "Nod to her":
                "Seeing my reaction, [k] smiles and looks back at Taro."
                
        show taro1 sit lookawaytalk
        k "Thanks, Taro!"

    elif lenience >= 2: 
        show taro1 sit lavgrin
        "At this point, [k] gives me a teasing look."

    show taro1 sit lookawaytalk

    k "Y'know, I rarely get compliments like that."

    k "It's always \"you're super hot\", or \"we should go out\"."

    k "But never a sweet one like \"you're pretty\"."

    show taro1 sit lavsmug

    "She sneaks a teasing glance at me."

    "You can't be teasing the both of us like this, [k]. . ."

    show taro1 sit lookawaygrin

    tar "R-Really?"

    k "Mhm."

    show taro1 sit lookawaytalk

    k "Y'know what, you're pretty cute yourself~"

    show taro1 sit lookawaygrin

    tar "W-Wha?!"

    show taro1 sit lookawaytalk

    k "Hehe~ I could never get reactions like that out of other boys."

    show taro1 sit lookawaysmugtalk

    stop music fadeout (6)

    k "Do you like me, Taro?"

    show taro1 sit lookawaysmug

    tar "E-Excuse me?"

    show taro1 sit lookawaysmugtalk

    k "I'm just checking something. Don't worry, I won't make fun of you. Neither will [m]."

    show taro1 sit lookawaysmug

    "I give him a nod."

    tar "S-S-So what if I do?"

    tar "I-I've never had a girlfriend before. And you're the most popular girl in school."

    tar "I-I can't help it if I feel {i}something{/i} right?!"

    show taro1 sit lookawaytalk

    k "Hehe~ Wow, I didn't think you'd confess so proudly."

    k "Thanks, Taro~ I appreciate it."

    show taro1 sit lookawaygrin

    "Taro goes completely red in the face."

    show taro1 sit lookawaytalk

    k "So, like. . ."

    k "If I pass a practice test, that means you did your job, right?"

    play music sex

    k "And I think someone like you deserves a. . .{w}reward♥"

    show taro1 sit lookawaysmug

    tar "A-A reward? What do you mean?"

    "She gives him a certain look. One I thought would be exclusive to me. . ."

    "And then, she uncrosses her legs."

    "Taro's eyes instinctually look down at her thighs."

    "[k] chuckles."

    show taro1 sit lookawaysmugtalk

    k "Like what you see?"

    show taro1 sit lookawaysmug

    tar "I-I'm sorry!"

    tar "I just don't have much experience so I can't help looking."

    show taro1 sit lookawaysmugtalk

    k "Aw, it's fine. You're doing me a favor, so I should give you something back."

    k "See~? Look."

    show taro1 panty with fastdissolve

    "[k] lifts up her skirt and exposes her black, laced panties to the both of us."

    "My eyes widen and I gulp."

    "Taro takes a sharp breath and basically stares holes into her."

    tar "Oh my god. . ."

    tar "U-Um, I. . ."

    tar "W-Wait! "

    "Taro locks eyes with me."

    tar "Y-Your boyfriend! A-Are you sure you should be doing this in front of him?"

    show taro1 sit lavgrin with fastdissolve

    k "Hm? Oh."

    show taro1 sit lavsmug

    k "I forgot you were here~"

    "She smirks and pokes at me a little bit."

    "I'll admit, that got me a bit, but it wasn't subtle at all."

    m "Don't try too hard, [k]."

    show taro1 sit lavgrin

    k "Okay~"

    show taro1 sit lookawaytalk

    k "Let's just say [m]'s fine with it."

    show taro1 sit lookawaygrin

    tar "W-What?!"

    show taro1 sit lookawaytalk

    k "That's how it is with us~"

    k "So? Do you like it?"

    show taro1 sit lookawaygrin

    tar "U-Um. . ."

    tar "I. . ."

    tar "O-Of course I do! "

    tar "T-This is the most I've ever seen from a real girl. . ."

    show taro1 sit lookawaytalk

    k "Oh, wow~ I'm your first?"

    show taro1 sit lookawaygrin

    tar "Y-Yeah. . ."

    k "Hehe~"

    show taro1 sit lavgrin

    "She giggles and glances at me."

    show taro1 sit lookawaytalk

    k "Y'know, the guys in my class get this view a~ll the time. Something like this is normal for us."

    show taro1 sit lookawaysmugtalk

    k "But we can go further if you want~"

    k "So about that righteward. If I do well enough. . ."

    show taro1 sit lookawaygrin

    "She leans in close to him. She pushes her hair over her ear and whispers loud enough for me to hear."

    show taro1 sit lookawaysmugtalk

    k "I'll let you do whatever you like with me~"

    show taro1 sit lookawaysmug

    "Taro's eyes look like they'll pop out of his head."

    tar "N-No way. Are you serious?"

    show taro1 sit lookawaytalk

    k "Very~ You're super cute, so I kinda wanna have some 'fun' with you, too."

    show taro1 sit lavgrin

    k "Would that be okay, dear?"

    menu:
        "Yeah" if lenience >=1: 
            m "Y-Yeah. That sounds good." 

            show taro1 sit lookawaytalk

            k "Yaay~"
        "Don't tease him too much, [k]. . ." if confidence >=1: 

            m "Yeah, but don't tease him too much, [k]. . ."

            show taro1 sit lookawaytalk

            k "Okaaay~"

    k "What about you, Taro? Are you okay with the two of us getting closer~♡?"

    show taro1 sit lookawaygrin

    tar "W-Wha, I. . . oh my god. . ."

    tar "A-Are you truly fine with this? I-I won't get in trouble?"

    show taro1 sit lookawaytalk

    k "Nope~ My sweet boyfriend and I are having fun in our own way. So getting you in trouble would hurt us, too."

    show taro1 sit lookawaygrin

    tar "I-If that's true, then, yes, please! I'll never get this chance again!"

    show taro1 sit lookawaytalk

    k "Yay~! But you can only do more if you help me pass, okay?"

    show taro1 sit lookawaygrin

    tar "Y-Yes, ma'am! I'll tutor like I've never tutored before!"

    show taro1 sit lookawaytalk

    k "Good~ I'm looking forward to it, Taro."

    show taro1 sit lookawaygrin

    tar "Same here. . ."

    tar "W-Well then, I'll take my leave now!"

    tar "T-Thank you for exposing yourself to me!"

    stop music fadeout(5)

    show taro1 sit lookawaytalk

    k "No problem~ Enjoy the rest of your day."

    "Taro frantically grabs all of his supplies and scrambles out of the room."

    hide taro1
    $ ex = "neutral"
    show kanade outfit ex at center
    with dissolve

    "[k] and I sit in silence for a few minutes."

    "Then. . ."

    $ ex = "sadbigsigh"

    k "Haaaaaaa~"

    $ ex = "neutral"

    m "T-That was great [k]. . ."
    
    $ ex = "happytalk"

    k "R-Really? H-Honestly, that had me kinda nervous."

    if FirstExposeHappened == False:
    
        k "I've never, uh, exposed myself on purpose like that before, hehe~"

    else:
        
        k "I'm still not used to it, hehe~"

    $ ex = "neutral"

    m "You're so beautiful, [k]."

    $ ex = "smugtalk"

    k "Oh? Now you try the sweet compliments?"

    $ ex = "smug"

    m "Why not? You said you like them."

    $ ex = "happytalkce"

    k "Dummy. You say better things all the time. Don't force it."

    $ ex = "grin"

    m "R-Right. Okay."

    m "But that {i}was{/i} pretty hot, even if you didn't do much."

    $ ex = "happytalk"

    k "Thanks~ He really is cute, so I'm looking forward to when we can do more♥"

    "After that, we had fun with each other before leaving the school for the afternoon."

    $ Taro = 1

    $ didfirstntrsforgallery = True

    $ renpy.end_replay()

    jump FirstChecks