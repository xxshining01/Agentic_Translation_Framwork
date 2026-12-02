label YuujiSuggest:

    hide kanade with dissolve

    if YuujiReAsk:
        jump .Asking

    play audio "Heartbeat.mp3"

    ". . ."

    ". . . . ."

    "It's been a while. . ."

    "And I'm. . . finally curious about [k]'s past with Yuuji."

    "He didn't seem happy when he saw me. But what was he like with her? Was he sweet? Was he assertive? How much different was he compared to me. . .?"

    "Does she ever miss him. . .?"

    "These thoughts race in my head."

    "I look over at [k], who's happily scrolling on her phone."

    "Would it be weird if I asked her?"

    "I mean, I guess we're already weird since I want her to fuck other guys, but still. . ."

    "This is an {i}ex{/i}. It's different than other random guys. . ."

    label .Asking:

    menu:
        "Should I actually ask her?"

        "Yes":
            jump .Yes

        "No":
            jump .No

label .No:

    $ YuujiReAsk = True

    "I shake my head."

    "No, no, I don't think I'm ready yet."

    "Let's just wait until I'm ready."

    jump rereturn

label .Yes:

    play audio "HeartbeatMultiple.mp3"

    "I'm. . . interested."

    "I really am."

    "I want to know what she did before we started dating."

    "I need to know how another. . . another guy had his way with her before she was with me."

    "I clench my fist and try to rest my racing heart."

    "Any second now I'll ask."

    "Just need to{nw}"

    k "Hey~"

    m "Whaaa-!?" with vpunch

    show yuuji 0-1 with dissolve

    "[k] dropped her phone and is now looking at me straight in the eyes."

    play audio "HeartbeatMultiple.mp3"

    m "W-What is it?"

    show yuuji 0-2

    k "What're you thinking about?"

    show yuuji 0-1

    m "I-I'm not uhh thinking about anything?"

    "I lied instinctively."

    show yuuji 0-3

    "[k] grins, then pokes my cheek."

    show yuuji 0-4

    k "I can always tell when you're lying."

    show yuuji 0-1

    "Her face softens."

    show yuuji 0-2

    k "Is it something you don't want to tell me?"

    k "I mean, I won't force you to tell me if you really don't want to."

    k "But it'd be nice, y'know~?"

    show yuuji 0-1

    "Right. That's just how she is."

    "I've made my decision already. . . I just have to answer her sincerity."

    play audio "Heartbeat.mp3"

    m "L-Listen, [k]."

    m "I love you."

    show yuuji 0-2

    k "Mhm~ I love you, too."

    show yuuji 0-1

    play audio "Heartbeat.mp3"

    "My heart jumps in my throat."

    stop music fadeout 3

    m "A-And I just want to know. . ."

    m "Have you ever said that to Yuuji?"

    show yuuji 0-6

    play audio "HeartbeatMultiple.mp3"

    "My breath quickens."

    "[k]'s eyebrows furrow as she looks at me with confusion."

    "Obviously she'd look like that. It's such a strange question."

    "But I want to know."

    "I need to know if she had actual feelings for him. . ."

    stop audio

    show yuuji 0-7

    k "Nope. Never did."

    show yuuji 0-6

    "I breathe a sigh of relief. That's comforting at least."

    show yuuji 0-7

    k "But why?"

    show yuuji 0-6

    "I avert my eyes a little."
    
    k "Hmmm?" 

    k "Hmmm, hmm~?"

    show yuuji 0-3

    "Then [k] grins."

    jump YuujiPrologue1

    
    










