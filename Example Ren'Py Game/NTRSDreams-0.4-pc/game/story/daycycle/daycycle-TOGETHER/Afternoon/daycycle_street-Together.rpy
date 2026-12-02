label street_together:
    $ ex = "neutral"        
    $ time_day = False                
    $ time_afternoon = True
    $ CityMain = True
    $ outfit = "afternoon"
    show bg city street behind kanade with dissolve
    show kanade outfit ex at right with shortmove
    show screen KanadeButton

    if "Street" in FirstTimeAfternoon:

        hide screen KanadeButton

        $ ex = "talk"

        k "Whew, it's pretty busy huh?"
        
        $ ex = "neutral"

        m "It is. Well, let's just see if we need to do anything before we head home."

        "Tutorial: \nYou may now explore the city. Some places will be open for you to pick up a job, while others cannot be accessed yet. If you don't have anything to do, you can head home and proceed."

        $ FirstTimeAfternoon.remove("Street")

    
    call screen LocationSwitch1
    window hide

    
    $ renpy.pause(hard=True)

