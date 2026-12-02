label DayCycleAloneDecisionMaking:
    $ overworld_together = False
    # $ Chosen_SchoolBoy = renpy.random.choice(SchoolBoys)
    
    $ ex = "happytalkce"

    k "Okay~!"

    scene black
    with fade
    scene bg classroom day with fade

    "A couple hours later..."

    m "Haaah. Finally done."

    "I stayed behind after school a bit to finish up some homework, letting [k] go out on her own."

    "And I guess... I wanted to wait a bit to try to catch her doing something on her own."

    "My body is pretty cold, but I'm... stupidly horny."

    "I step out into the hallway."

    "Seems like most people are gone by now."

    "Where should I check?"

    if SchoolAloneTutorial == False:
        $ SchoolAloneTutorial = True
        "{i}You may now go explore the school by yourself. There is only one event in the Bathrooms (V0.4). Thank you.{/i}"

    $ SchoolRoom = True
    hide screen daboyz
    call screen arrow
    


    