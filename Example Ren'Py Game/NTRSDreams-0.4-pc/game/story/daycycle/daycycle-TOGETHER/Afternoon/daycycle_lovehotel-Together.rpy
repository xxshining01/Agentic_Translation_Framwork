label lovehotel_together:
    $ CityLoveHotel = True
    show bg lovehotelint behind kanade with dissolve
    show screen KanadeButton

    if "Love" in FirstTimeAfternoon:

        hide screen KanadeButton
    
        $ ex = "sur-talk"

        k "W-Wait, isn't this the place you mentioned before?"

        $ ex = "sur"

        m "Y-Yeah. I just wanted to double check the way to make sure it's safe."

        $ ex = "talk"

        k "Why?"

        $ ex = "neutral"

        m "Um. . . For us. To use it."

        $ ex = "horniom"

        k "R-Right."

        $ ex = "hornihtalk"

        play audio "Heartbeat.mp3"

        k "Well, I'm not ready today, but maybe next time~"

        $ ex = "horngrin"

        m "Yeah. . ."

        "Let's come when she's ready."

        $ ex = "neutral"

        $ FirstTimeAfternoon.remove("Love")

    call screen LocationSwitch1
    window hide
    
    $ renpy.pause(hard=True)
