label alley_alone:

    $ CityAlley = True
    show bg alley with dissolve

    if "Alley" in FirstTimeAfternoonAlone:

        "This place is as much of a mess as usual."

        "But I can walk around here without having to worry about [k]."

        "Maybe I can set up a surprise for her one day. . ."

        ". . ."

        "We'll see."

        $ FirstTimeAfternoonAlone.remove("Alley")

    call screen LocationSwitch1
    window hide

    
    $ renpy.pause(hard=True)