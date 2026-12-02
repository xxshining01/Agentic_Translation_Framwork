label maid_together:
    $ CityGreen = True
    show bg maidcafe behind kanade with dissolve
    show kanade outfit ex at right
    show screen KanadeButton

    if "Maid" in FirstTimeAfternoon:
        hide screen KanadeButton
        hide screen arrow

        $ ex = "happytalk"

        show kanade outfit ex at pop

        k "Oooh~ Is this a maid cafe? How come I've never seen this place before?"

        $ ex = "grin"

        m "Must've just popped up. You know how these things come and go."

        "Right. There are a few customers and maids walking by."

        $ ex = "happytalkce"

        k "Ohmigosh those uniforms are so cuute~!"

        $ ex = "happytalk"

        k "I'd like to wear one of those some day."

        $ ex = "neutral"

        ". . ."

        "[k] in {i}that{/i}?"

        hide kanade outfit ex
        show maid uni1         
        with dissolve

        ". . ."

        ". . ."
        
        "Yeah, I'd die if she put that on."

        "And. . . imagining her wearing that in front of other guys makes me hard."

        $ ex = "happytalk"

        hide maid with dissolve

        show kanade outfit ex at right, pop

        show maid grin at left with moveinleft

        "Suddenly, one of the maids comes over with a smile."

        $ ex = "grin"

        show maid htalk

        "Maid" "Welcome! Just the two of you?"

        show maid grin

        m "Mm, no, sorry. We just wanted to see what the inside was like."

        $ ex = "happytalkce"

        k "Yeah, this place is cute!"

        $ ex = "grince"

        show maid htalk

        "Maid" "You're cute too!"

        show maid 

        $ ex = "talk"

        show kanade outfit ex at pop

        show maid talk

        "Maid" "Hey, this might sound weird, but do you want to start working here? We're always looking to hire cute girls."

        show maid neutral

        $ ex = "happytalk"

        k "Heh~ Really?"

        $ ex = "grin"

        "[k] sneaks me a look, while I just shrug. It's her decision."

        $ ex = "happytalk"

        k "Well~ I dunno. I'm not really lookin' for a job, yet. Can I get back to you on that?"

        $ ex = "grin"

        show maid htalk

        "Maid" "Aw, sure. Just so you know, I think you'd do great! If you ever do need one, just let us know, 'kay?"

        hide maid neutral with moveoutleft

        "With that, she turns around and starts servicing the customers."

        $ ex = "happytalk"

        k "Whadda ya think?"

        $ ex = "neutral"

        m "Hm? It depends if you want to or not, doesn't it?"

        $ ex = "talk"

        k "Yeah, I guess you're right."

        $ ex = "neutral"

        "She pauses and puts a finger to her lips."

        $ ex = "talk"

        k "Well, lemme just get right to it then."

        $ ex = "smug"

        show kanade outfit ex at center with shortmove

        "She gets closer to me and puts her head on my shoulder, leaning in close to my ear."

        $ ex = "smugtalk"

        play audio "HeartbeatMultiple.mp3"

        k "I'm just saying~ If I work here some guys might ask me to give them some {i}extra{/i} service~"

        $ ex = "smug"

        ". . .{p}. . . . ."

        "She's right. That's. . ."

        menu:
            "Hot.":
                $ MaidSmegs = True

                m "Hot. . . "

                $ ex = "smugtalk"

                k "Right~? So? Would you want me to do it?"

                $ ex = "smug"

                m "If you're comfortable. . ."

                $ ex = "grin"

                "[k] grins at me and kisses my cheek."

                $ ex = "happytalk"

                k "Then I'll do it~"

                $ ex = "talk"

                k "Ah, but I'll be the only one working here. You won't get to see if you aren't here."

                $ ex = "happytalk"

                k "How about I make them take pictures to compensate me. Then I can send them straight to you~"

                $ ex = "grin"

                "I gulp."

                m "Y-Yeah. That sounds good."

                $ ex = "happytalkce"

                k "Yay~ Okay! I'll go let them know okay?"

                $ ex = "grin"

                m "Right. . ."

                hide kanade outfit ex with dissolve

                "[k] working here and letting other guys touch her while she works?"

                "That's too exciting. . ."


            "Not good. . .":
                
                m "Not good. I don't want guys to harrass you when you're trying to work."

                m "And besides, if you're the only one working, then I wouldn't even get to see it. . ."

                $ ex = "smugtalk"

                k "Hehe~ There are ways around that y'know?"

                $ ex = "smug"

                "But still. . ."

                $ ex = "happytalk"

                k "But okay. If you don't want me too, that's fine. If anyone tries anything I'll kick the shit outta them!"

                $ ex = "neutral"

                "I smile at her."

                m "Thanks, [k]. Try not to do that though. Wouldn't wanna lose your job as soon as you get it."

                $ ex = "happytalkce"

                k "I know, I know~ Just sayin'."

                $ ex = "happytalk"

                k "Well, I'll go let her know that I'll work here, 'kay?"

                hide kanade outfit ex with dissolve

                m "Right."

        show kanade outfit ex at center with dissolve

        "After a few minutes of [k] talking with the maid from earlier. . ."

        $ ex = "happytalkce"

        k "I got the job!"

        $ ex = "grince"

        m "Congrats."

        $ ex = "happytalk"

        k "Thanks. Although there are barely any requirements to join hehe."

        k "She basically said I can come in whenever. Seems like they've got a lot of dedicated maids working here, so I'll always be an added bonus."

        $ ex = "confidenttalk"

        k "Which I am ABSOLUTELY fine with!! Cute fit and a job I can go to whenever I want? STEAL!"

        $ ex = "neutral"

        m "Right, right, congrats, congrats. When do you plan to go in?"

        $ ex = "talk"

        k "Hmmm. . . Whenever you want me to, I guess. Or whenever I'm free."

        $ ex = "neutral"

        m ". . ."

        m "Well, okay."

        m "Do it well, but try to have fun, yeah?"

        $ ex = "happytalk"

        k "I know~"

        $ ex = "grin"

        "After that, the two of us leave the cafe."    

        $ FirstTimeAfternoon.remove("Maid")
        $ CityGreen = False
        jump Street
    

    ##Related to event in Afternoon Events Tree file, line 5
    if DeniedFirstMaidJob:

        $ DeniedFirstMaidJob = False

        hide screen KanadeButton

        $ ex = "happytalk"

        k "Oh~! Do we have time for my first job?"

        $ ex = "grin"

        menu:
            "Yes":
                $ CityGreen = False
                
                m "Yeah, why not. We're here anyways."

                $ ex = "happytalkce"

                k "Yay~!"

                $ ex = "grin"

                stop music fadeout 2

                "We might as well if we're here."

                "And that also means she'll finally start working here. . . wearing that uniform in front of other men."
                
                jump First_Maid_Job

            "No":
                m "Sorry, no, just had to check on something."

                $ ex = "happytalk"

                k "Aww, okay."

    if FirstMaidJob:
    
        $ CityGreen = False

        hide screen KanadeButton

        $ ex = "happytalk"

        k "Wanna hang out with me for work?"

        $ ex = "grin"

        menu:
            "Yes":

                m "Sure, I have time."

                stop music fadeout 2

                $ ex = "happytalkce"

                k "Yay~!"

                $ ex = "grin"

                jump Second_Maid_Job

            "No":

                m "Not today, [k]."

                $ ex = "happytalk"

                k "Aww, then I'll work next time then."

                $ ex = "grin"

    call screen LocationSwitch1
    window hide
    
    $ renpy.pause(hard=True)
