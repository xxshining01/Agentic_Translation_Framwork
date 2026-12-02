label outside_together:
    show bg school ext day behind kanade with dissolve
    show kanade outfit ex at right
    
    $ SchoolExt = True
    if "SchoolExt" in FirstTimeSchoolVisit:
        hide screen KanadeButton
        $ ex = "sadbigsigh"
        
        k "Uwaaa~ The sun's too bright."

        $ ex = "poutce"

        m "Hm? Seems normal to me."

        $ ex = "happytalk"

        k "Geh, you just don't get it. Let's find some shade when we can~"

        $ ex = "neutral"

        "Since school's out, we can probably just leave. Although I do notice some guys nearby eyeing [k]. . ."

        $ FirstTimeSchoolVisit.remove("SchoolExt")

        #show screen TalkButtons

    
    call screen LocationSwitch1
    window hide
    $ renpy.pause(hard=True)