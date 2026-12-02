label street_alone:
    $ time_day = False                
    $ time_afternoon = True
    $ CityMain = True
    $ outfit = "afternoon"
    show bg city street behind kanade with dissolve

    if "Street" in FirstTimeAfternoonAlone:
        
        "Now that [k]'s not here, I might have a little more freedom in what I can do."

        "I can still shop and work alone, but. . ."

        play audio "Heartbeat.mp3"

        "I guess I have the added bonus knowing that my girlfriend can be out there having fun by herself. . ."

        "Fuck. . . That's pretty hot."

        "{i}This option is limited in this update. The only available event is at the convenience store job (V0.3.5) AND the maid cafe (v0.4). Thank you.{/i}"
        
        $ FirstTimeAfternoonAlone.remove("Street")

    call screen LocationSwitch1
    window hide

    
    $ renpy.pause(hard=True)