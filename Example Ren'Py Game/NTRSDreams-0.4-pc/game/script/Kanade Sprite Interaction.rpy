label kanade_sprite_talk:

    hide screen KanadeButton
    hide screen daboyz
    hide screen LocationSwitch1
    show kanade outfit ex

    $ ex = "happytalk"

    k "What's up?"

    $ ex = "neutral"
    
    $ sprite_talk = True
    menu:
        "Hi":
            "Hi."

            $ ex = "happytalk"

            k "Hi? That's it?"

            $ ex = "happytalkce"

            k "Weirdo."

        "Love you":
            
            k ". . ."

            k ". . . "
            
            $ ex = "happytalkce"

            k "Shut up."

            $ ex = "happytalk"

            k "Love you, too~"
        
        "Let's find someone for you to uhh..." if GameOpened:

            $ ex = "sur-talk"

            k "Huh?"

            k "Now?"

            $ ex = "horni"

            "[k] blushes and looks away."

            $ ex = "hornihtalk"

            k "S-Sure~"
        
        "Nothing":
            pass

    $ sprite_talk = False

    
    
    
    
    
    
    
    ## Transition back to where sprite was clicked
    # at school

    if SchoolRoom:
        jump classroom_together
    if SchoolHallway:
        jump hallway_together
    if SchoolBthrm:
        jump bathroom_together
    if SchoolBthrmInt:
        jump bathroomint_together
    if SchoolRooftop:
        jump rooftop_together
    if SchoolExt:
        jump outside_together
    
    # outside

    if CityMain:
        jump street_together
    if CityConvenience:
        jump convenience_together
    if CityLoveHotel:
        jump lovehotel_together
    if CityGreen:
        jump maid_together
    if CityAlley:
        jump alley_together



    
    