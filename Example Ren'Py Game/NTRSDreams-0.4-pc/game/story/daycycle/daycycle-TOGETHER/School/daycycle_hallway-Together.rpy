label hallway_together:
    show bg school hallway day behind kanade with dissolve
    
    if "Hallway" in FirstTimeSchoolVisit:
        hide screen KanadeButton


        $ ex = "neutral"
        
        "As soon as we walk out of the room, I see a few people staring at us."

        "Tanaka and Taro for example. But also a couple other guys. . ."

        $ ex = "happytalkce"

        k "Haaa~ It's pretty nice out here, huh. Super cool."

        $ ex = "neutral"
        
        m "It is. . ."

        $ FirstTimeSchoolVisit.remove("Hallway")
    $ ex = "neutral"
    
    #show screen TalkButtons
    
    window hide dissolve
    $ SchoolHallway = True
    show screen daboyz
    show screen KanadeButton
    call screen arrow
    
    $ renpy.pause(hard=True)