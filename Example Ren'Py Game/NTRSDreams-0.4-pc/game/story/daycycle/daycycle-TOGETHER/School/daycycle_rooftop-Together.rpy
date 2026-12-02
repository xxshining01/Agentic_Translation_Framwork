label rooftop_together:
    
    show bg rooftop behind kanade with dissolve
    show kanade outfit ex at right
    $ SchoolRooftop = True

    if "Rooftop" in FirstTimeSchoolVisit:

        hide screen KanadeButton

        $ ex = "happytalkce"

        k "Haaa~ The breeze is so nice up here!"

        $ ex = "grin"

        m "It is, isn't it?"

        $ ex = "happytalk"

        k "Ooh! Look, look, is there a party going on in the park over there?"

        $ ex = "neutral"

        m "Hmm? Looks like it? Way too far for me to see, though. How the hell can you?"

        $ ex = "happytalkce"

        k "Hehe~ I've got perfect vision, mister!"

        $ ex = "grin"

        m "Aaalright, stop now before you get your ego boosted more."
        
        $ ex = "happytalk"

        k "Never!"

        $ ex = "grin"

        "Hmm. . . The rooftop, though? "

        "It's pretty quiet and isolated up here."

        play audio "Heartbeat.mp3"

        "I wonder if. . ."

        "Maybe next time."

        $ FirstTimeSchoolVisit.remove("Rooftop")
    
    call screen LocationSwitch1
    window hide
    $ renpy.pause(hard=True)

