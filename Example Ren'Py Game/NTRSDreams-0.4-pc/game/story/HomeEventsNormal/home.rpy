label HomeEvening:
 
    scene bg street evening with dissolve
    scene bg livingroom with dissolve
    scene bg bedroom    
    $ outfit = "athome"
    
    show kanade outfit ex at center
    with dissolve

    play music theme
    ##Mostly keep it to the bedroom. If we reach the point of her inviting people over, just keep it to the menu style choices.
    ##Choices: Ask about her encounter, have smegs, or go to sleep

    if EveningTutorial:
        $ EveningTutorial = False
        $ ex = "sadbigsigh"
        "As soon as we get home, [k] runs up the stairs and jumps into my bed."

        k "Gaaah, so tired. . ."

        $ ex = "poutce"

        m "We barely did anything today."

        $ ex = "happytalk"

        k "And? I'm tired anyways!"

        "Right, right, that's just how she is."

        jump HomeSex1

    $ ex = "happytalkce"

    k "Ahh~ We're home~"

    $ ex = "grin"

    "So what should we do tonight?"

    label rereturn:

    menu:

        "Let's have sex":

            $ ex = "grince"

            "The two of us had sex until we passed out. . ."

            jump daycycle
            

        "Let's just sleep":

            $ ex = "poutmo"
            
            k "Aww, we're sleeping already?"

            $ ex = "pout"

            m "I am, at least. We've gotta wake up early anyway."

            $ ex = "sadbigsigh"

            k "Boo. Buzzkill."

            $ ex = "happytalk"

            k "Mm, meh, whatever. You get some sleep, lazy boy."

            $ ex = "neutral"

            m "Okay, okay."

            "I carress her cheek and hug her."

            m "Love you."
            $ ex = "happytalk"

            k "Mmh~! Love you too, [m]~"

            $ ex = "neutral"

            "As soon as I close my eyes, I fall asleep."

            jump daycycle

        "Ask about Yuuji" if GameOpened == True or Yuuji >= 1:

            if Yuuji == 0:
                jump YuujiSuggest

            if Yuuji >= 1:
                
                if Yuuji == 3:
                    
                    
                    if YuujiBegin == False:
                        $ YuujiBegin = True
                        jump .nomore
                        
                    else:
                        
                        jump YuujiStart
                
                if Yuuji == 4:
                    "No further content available."
                    
                    jump rereturn
                    


                $ ex = "smugtalk"

                stop music fadeout 3

                k "Hmm~? You wanna know about more things I did with Yuuji~?"

                $ ex = "smug"

                m "Y-Yeah."

                "[k] grins."

                $ ex = "happytalk"

                k "Okay, let's get ready, then~"

                scene bg bedroom with fade

                "After a while, the two of us are in bed naked."

                if Yuuji == 1:
                    jump YuujiPrologue2

                if Yuuji == 2:
                    jump YuujiPrologue3

                label .nomore:

                $ ex = "happytalk"

                k "Hmm? I don't have any more stories to tell."

                $ ex = "smugtalk"
                
                k "Unless I'm lying of course~"

                $ ex = "grince"

                m "Oh shut up."

                $ ex = "neutral"

                "But that's right. She broke up with him soon after her last story. . ."

                "If I want more stories I need to. . . Go further."

                "{i}To continue Yuuji's story, ask about him one more time.{/i}"

                jump rereturn
            
    label YuujiStart:        

        "She doesn't have any more stories to tell me."

        "But. . . I can. . . ask her to go further."

        "So should I ask her to take the next step with Yuuji in front of me. . .?"

        "{i}Warning: This is netorase. There will be heavier/more \"lenient\" scenes in this story, especially the beginnning, although that will be subject to change depending on your choices in the future.{/i}"

        menu:

            "Yes.":
                $ Yuuji += 1
                stop music fadeout 3
                jump Yuuji4
            "No.":
                "N-No. Not yet."

                "I don't want to see that, at least right now."

                "Maybe some other time."

                jump rereturn



            







        