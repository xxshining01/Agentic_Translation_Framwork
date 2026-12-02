label CombFirst:

    hide screen KanadeButton

    $ FirstTimeAfternoon.remove("Conven")

    $ ex = "happytalk"

    k "Oh hey! Didn't that worker guy say we should drop by when we're free?"

    $ ex = "happytalkce"

    k "OH! And didn't he say we could {i}get{/i} free stuff?!"

    m "Only you specifically, though."

    $ ex = "grin"

    "[k] grins and taps her index and thumb against each other."

    $ ex = "happytalk"

    k "Free shit for me is free shit for us, babe."

    $ ex = "grin"

    m "Okay, okay, well let's see."

    "The two of us make our way through the store until we come across the man we always see in the mornings."

    "As soon as he sees us, he smiles and waves us over."

    show wakana talk at left with moveinleft

    "Worker" "Yo guys. What do you need? You need to buy anything?"

    show wakana

    menu:
        "Not today.":
            m "Sorry man, not today. Just though to drop by before we head home."

            $ ex = "happytalkce"

            k "Yep! Oh, hey, [m] can we buy some snacks? We're running low at home."

            $ ex = "neutral"

            m "Sure."

            show wakana talk

            "Worker" "Well, if you ever need anything else, just drop by."

            "Worker" "Got some special stuff for you, [k], so whenever you're free, 'kay?"

            show wakana 

            $ ex = "happytalk"

            k "Okay~"

            $ ex = "neutral"

            m "S-Sure. . ."
            scene bg city street
            show kanade outfit ex at center
            with fade
            "After [k] gets some snacks, the two of us exit the convenience store."

            

            "He's really adamant on getting [k] to come to him. . ."

            play audio "Heartbeat.mp3"

            "If she asked him to fuck her, he'd say yes immediately."

            "{i}*Gulp*{/i}"

            $ ex = "talk"

            k "Hm? What's up?"

            $ ex = "pensive"

            m "Oh, uh, nothing."

            k ". . . . ."

            $ renpy.pause(1) 

            $ ex = "smug"

            $ renpy.pause(1)

            $ ex = "smugtalk"

            play audio "Heartbeat.mp3"

            k "I'm not against it if you want it, y'know~"

            $ ex = "smug"

            m "! ! !"

            m "U-Uh, want what?"

            "[k] pushes me with her shoulder and grins."

            $ ex = "smugtalk"

            play audio "Heartbeat.mp3"

            k "Letting him play with me~"

            $ ex = "smug"

            "Fuck."

            "It's like she's reading my mind. She always knows the right thing to say."

            m "I have thought about it. If you're okay with it, I'll let you know when I'm ready. . ."

            $ ex = "happytalkce"

            k "Mm~ Sounds good. I'll always be ready to have fun~"

            $ ex = "neutral"

            m "Chill out a bit, [k]."

            $ ex = "happytalk"

            k "Hehe~ Okay~"
            $ ex = "neutral"

            "I wonder what'll happen if I pick this job up. It's. . . a little exciting."

        "Are there any job openings?":
                
            m "Actually, I was wondering if there were any job openings here."

            label jobpickup1:
            $ PickConvenJob = True

            "The man's eyes light up, and he rushes over to me."

            show wakana talk at left with moveinleft

            "Worker" "Are you serious?! You're not joking right?!"

            show wakana 

            m "U-Uh, yeah. I need cash, so I need a job."

            show wakana talk

            "Worker" "Ahhh, thank god. We've been looking for more workers."

            "Worker" "As much as I wanna say yes, I gotta double check with my boss. Gimme a 'sec, 'kay?"

            hide wakana with moveoutleft

            m "Sure."

            "He turns on his heels and heads back into the staff room."

            "After a few minutes, the worker walks out, followed by an older, pudgier man."

            show wakana behind kanade at left 

            show tenka talk behind kanade 
            
            with moveinleft

            "Older Man" "So you're the one looking for a job, eh?"

            show tenka

            m "Y-Yeah."

            "This is weird. I wasn't expecting to meet with a manager so soon."

            "He walks around me, looking me up and down. {p}Then he nods."

            show tenka talk

            "Older Man" "You'll do fine. You're hired."

            show tenka

            $ ex = "grince"

            m "Hm? Just like that?"

            show tenka talk

            "Older Man" "Frankly, we need all the help we can get. If you're some no-good ass, we'll beat the shit out of you and kick you out. Simple as that."

            show tenka

            show wakana talk

            "Worker" "Yep, what he said. And you're a decent guy, so you'll be fine."

            show wakana 

            $ ex = "grin"

            m "Thanks, I guess? But if it works out, then great."

            "The older man then turns to [k], who has a big smile on her face."

            $ ex = "sur"

            "And he does the same to her--Scanning her up and down."

            "But he does it a lot longer than he did with me."

            $ ex = "pensive"

            "Soon, he stops, a smile spread on his face."

            show tenka talk

            "Older Man" "You're hired, too. Come in whenever you feel like it."

            show tenka

            $ ex = "talk"

            k "H-Huh? {p}I wasn't looking for a job, though?"

            show tenka talk

            $ ex = "pensive"

            "Older Man" "If you ever need extra cash, you're free to work."

            show tenka
            hide tenka with moveoutleft

            "With that, he nods and walks back into the staff room."

            show wakana talk

            "Worker" "Nice! You got hired, too, [k]!"

            show wakana 

            $ ex = "talk"

            k "Uhhhhh. . . Yay~?"

            $ ex = "pensive"

            show wakana talk

            "Worker" "What he said, though. Just come in whenever."

            "Worker" "We're here all the time, so we're never too out of staff."

            "Worker" "Ugh, and honestly even if you show up, it won't lessen the pain of dumbass customers coming in."

            show wakana 

            m "Gotcha. . ."

            show wakana talk

            "Worker" "Ah right. I should introduce myself, huh? I'm Wakana! And the manager's name is Tenka. But yeah, welcome aboard! We can hook you up with uniforms on your first day."

            $ ex = "talk"

            show wakana 

            k "Right. I see."

            k "We'll uh, get back to you then, okay?"

            $ ex = "neutral"

            show wakana talk

            "Wakana" "Yerp. See ya!"

            show wakana 
            hide wakana with moveoutleft

            show kanade at center with shortmove

            "As soon as he leaves, [k] grabs my hand and pulls me away towards the aisles."

            $ ex = "angrytalk"

            k "They're so obvious."

            $ ex = "angry"

            m "Yeah. They think they can get a chance to do stuff with you while you're working."

            $ ex = "angrytalksmall"

            k "Like hellooo? Who the hell just hires someone on the spot like that?"

            $ ex = "angry"

            m "Well, I do think they mean it when they say-"

            $ ex = "angrytalk"

            k "Gah! I know! I'm just venting! !"

            $ ex = "sadbigsigh"

            k "Haaa. . ."

            $ ex = "poutce"

            m ". . . . ."

            $ ex = "talk"

            k "And? What're you thinking?"

            $ ex = "pensive"

            menu:
                "Ask her to do it.":
                    m "I'd like to see you do it with them. . ."

                    $ ex = "talk"

                    k "Really?"

                    $ ex = "pensive"

                    m "Yeah. As long as you're okay with it, obviously. . ."

                    $ ex = "angry"
                    
                    $ renpy.pause(1)

                    $ ex = "sadbigsigh"

                    $ renpy.pause(1)

                    $ ex = "neutral"

                    "Despite looking a little annoyed for a second, she sighs. Then, she smiles at me."

                    $ ex = "talk"

                    k "Haaa, sure why not."

                    $ ex = "smugtalk"

                    k "You fuckin' perv~"

                    $ ex = "smug"

                    m "Yeah. . ."

                    $ ex = "happytalk"

                    k "Aw, jeez. Well, I guess it could be fun."

                    k "It's a bit naughty to do that kinda stuff while we're working isn't it?"

                    $ ex = "neutral"

                    m "Y-Yeah. That's why it's hotter."

                    $ ex = "happytalk"

                    k "Hehe~ You're getting me a bit excited now~"

                    $ ex = "happytalkce"

                    k "Sure. I'll do it."

                    $ ex = "grin"

                    m "Thanks, [k]."

                    $ ex = "happytalk"

                    k "Of course~ Anything to make you happy."

                    $ ex = "grin"

                    "With that, the two of us leave the store."

                    show kanade at right with shortmove
    
                "Tell her to refuse them.":

                    $ conbini_refuse = True

                    m "Um. . . I don't want you to do anything with them. At least for now."

                    $ ex = "talk"

                    k ". . ."

                    k "Really?"

                    $ ex = "pensive"

                    m "Yeah."

                    $ ex = "happytalk"

                    k "Huh! That's surprising!"

                    $ ex = "neutral"

                    m "I mean, it sounded like you were upset at them, so I don't want you to do it if you don't."

                    $ ex = "talk"

                    k "Hmm. . . Honestly, I wouldn't have a problem with it."

                    $ ex = "smugtalk"

                    k "But! If you don't want me to, then I don't either."

                    $ ex = "smug"

                    m "Thanks, [k]."
                    
                    $ ex = "happytalk"

                    k "Hehe~ Well, just lemme know if you ever wanna change your mind."
                    $ ex = "grin"
                    "With that, the two of us leave the store."

                    show kanade at right with shortmove

                    
    $ CityConvenience = False
    jump Street
