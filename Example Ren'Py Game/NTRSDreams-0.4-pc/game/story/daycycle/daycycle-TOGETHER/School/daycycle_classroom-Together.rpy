label classroom_together:

    $ ex = "neutral"
    show bg classroom day behind kanade with dissolve
    
    $ SchoolRoom = True
    
    if "Classroom" in FirstTimeSchoolVisit:

        $ ex = "pensive"
        
        "Mr. Sanada" "Alright, take care on your way home, everyone."
        
        "The day came and went like normal."

        $ ex = "grin"

        show kanade at center with shortmove

        "[k] turned around in her desk and sent me a broad grin."

        "Suddenly, she stood up and threw her arms in the air."

        $ ex = "happytalkce"

        k "We're free!!!"

        $ ex = "happytalk"

        k "Hey, hey! What should we do now?"

        $ ex = "grin"

        m "We're basically free now, so we can do whatever."

        "I do notice Haruto in the corner of the room looking at us, but I don't know yet."

        "Anyway, let's see what we can do."

        show kanade at right with shortmove

        $ FirstTimeSchoolVisit.remove("Classroom")
        
    show screen daboyz
    show screen KanadeButton
    
    call screen arrow

    
    window hide dissolve
