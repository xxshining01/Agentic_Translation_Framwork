label afternoon_decide: 
    $ ex = "neutral"        
    $ time_day = False                
    $ time_afternoon = True
    $ CityMain = True
    $ outfit = "afternoon"
    show bg city street behind kanade with dissolve
    show kanade outfit ex at right with shortmove

    ## Automatic.

    if GameOpened == True and FirstMaidJob == False and DeniedFirstMaidJob == False and MaidFirstWorkProposal == False:
        $ MaidFirstWorkProposal = True
        hide screen KanadeButton

        "We start walking when suddenly [k] stops."

        $ ex = "happytalk"

        k "Oh- Hey, [m]. I've been kinda thinking about that job at the cafe."

        k "I'm not really comfortable gettin' all frisky the first time if you're not there."

        k "Like I am so down to get touched and all that outside, but if it's work it's different."

        k "What do you think? You have some free time for the rest of the day?"

        $ ex = "neutral"

        menu:
            "Go with her to the cafe":
                m "Sure, [k]. Let's go."

                $ ex = "happytalkce"

                k "Yay~!"

                $ ex = "grin"

                "So we make our way to the cafe, where. . . she'll be wearing that uniform in front of other men."

                jump First_Maid_Job

            "Not yet":

                $ DeniedFirstMaidJob = True

                $ ex = "grin"

                m "Sorry, [k]. I think I have other plans I want to do."

                $ ex = "happytalk"

                k "Oh no worries! Next time then."

                jump Street
    
    ## If denied going to the maid cafe job, go to #maid-cafe-together

        
    
    if GameOpened:
        "Should I be with [k] or let her go on her own?"
        menu:
            "Be with [k].":

                $ overworld_together = True

                jump Street

            "Go alone.":
                
                hide screen KanadeButton

                m "Mind if we split up for now, [k]?"

                $ ex = "talk"

                k "Hm~ Got something you need to do?"

                $ ex = "neutral"

                m "Yeah. . ."

                $ ex = "sadbigsigh"

                k "Bleh, okay."
                
                $ ex = "happytalk"

                k "Let's meet before we go home then, okay?"

                $ ex = "grin"

                m "Sure. Thanks. Love you."

                $ ex = "happytalkce"

                k "Love you, too~"

                hide kanade with dissolve

                "And then [k] leaves."

                #"To be added"
                #$ overworld_together = True

                hide kanade

                $ overworld_together = False
                jump Street
    else:
        jump Street
