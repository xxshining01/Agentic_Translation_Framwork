label alley_together:    
    hide screen KanadeButton
    $ CityAlley = True
    show bg alley behind kanade with dissolve
    show kanade outfit ex at right
    
    
    if "Alley" in FirstTimeAfternoon:

        hide screen KanadeButton

        $ ex = "talk"
        
        k "Uwa~ Why're we here [m]?"

        $ ex = "pout"

        m "It can be a shortcut to get home. We just never use it because, well. . ."

        "A large man in raggedy clothes glares at us as he walks by."

        $ ex = "angrytalk"

        k "It's sketch, no shit!"

        $ ex = "angry"

        "It's true. It's a pretty sketchy place. This alley really is the shortest route between our houses and school, but it's pretty scary." 
        
        if risacity:
            "But this is the way to the love hotel I saw Risa go into. . ."
        
        else:

            "In fact it leads somewhere else, but I don't know where specifically."

        $ ex = "pensive"

        show uglybas at left with moveinleft

        "Even now, there are a lot of suspicious guys staring at us."

        $ ex = "angry"

        "Most are looking at [k] specifically. . ."

        ". . . . ."

        show kanade outfit ex at center with shortmove

        hide uglybas with dissolve

        "[k] pinches me."

        m "Ow."

        $ ex = "angrytalksmall"

        k "Don't even think about it."

        $ ex = "talk"

        k "I-I'm not ready for these kindsa guys yet. . ."

        $ ex = "pensive"

        "I did think about it. . . But even I'm not ready to see these kinds of guys put their hands on [k]."

        "It still sounds hot though. . ."

        m "It's okay. I won't ask you yet."

        $ ex = "angrytalk"

        k "'Yet'. Pervert."

        $ ex = "angry"

        "I just nod at her."

        $ ex = "grin"

        show kanade at right with shortmove

        "For now, let's avoid this area."

        $ FirstTimeAfternoon.remove("Alley")
        $ CityAlley = False
        jump Street

    $ ex = "talk"

    show uglybas at left with dissolve

    k "Do we have to be here. . .?"

    $ ex = "grin"

    m "Sorry, just got curious."

    hide uglybas with dissolve

    call screen LocationSwitch1
    window hide
    
    $ renpy.pause(hard=True)

