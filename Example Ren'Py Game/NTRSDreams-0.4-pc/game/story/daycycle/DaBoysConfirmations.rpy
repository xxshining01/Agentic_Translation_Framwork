label HarutoConf:
    $ SchoolRoom = False
    hide screen daboyz with dissolve
    hide screen KanadeButton
    if Haruto == 0:
        

        $ didfirstntrsforgallery = True
        $ HarutoFirstTimeTransitionClassroom = True
        jump HarutoFirst
    elif Haruto <= 2:
        show haruto htalk at left with moveinleft
        har "O-Oh, hey, [k]! Thanks for last time."
        show haruto
        $ ex = "happytalk"
        k "You're welcome~ It was fun!"
        $ ex = "smugtalk"
        k "My boyfriend thinks so, too~"
        $ ex = "grin"
        "Haruto grimaces a bit when she says that, but he immediately shakes it off."
        show haruto htalk
        har "By the way, we've got cleanup duty again today."
        har "You free?"
        show haruto
        "[k] looks at me."
        menu:
            "Yeah":
                m "We're free."
                $ ex = "happytalkce"
                k "Yep!"
                $ ex = "happytalk"
                play audio "Heartbeat.mp3"
                k "Let's get to work Haruto~"
                $ ex = "grin"
                show haruto htalk
                har "Sweet, let's go!"
                
                if Haruto == 1:
                    jump Haruto2
                if Haruto == 2:
                    jump Haruto3

            "Not yet.":
                m "Not yet, sorry."
                $ ex = "happytalkce"
                k "You heard him! See ya next time, 'kay?"
                $ ex = "grin"
                show haruto talk
                har "S-Sure."
                hide haruto with moveoutleft
                jump Classroom
    elif Haruto == 3:
        $ SchoolRoom = False
        $ harutocheck = True
        jump harutocheck
    
    elif Haruto >= 4:
        "Work in progress"
        jump Classroom
    
    #show screen TalkButtons
    
    
    $ renpy.pause(hard=True)

label TanakaConf:
    $ SchoolHallway = False
    hide screen daboyz with dissolve
    hide screen KanadeButton
    
    if Tanaka == 0:
        $ didfirstntrsforgallery = True
        jump TanakaFirst
    elif Tanaka <= 2:
        show tanaka htalk at left with moveinleft
        tan "Hey guys. You down for more?"
        show tanaka
        "[k] looks at me expectantly."

        menu:
            "Yeah":
                m "Y-Yeah."
                $ ex = "happytalkce"
                k "Yay~"
                $ ex = "happytalk"
                play audio "Heartbeat.mp3"
                k "Let's have some fun Tanaka~"
                $ ex = "grin"
                show tanaka htalk
                tan "Sure thing. Let's head over to the room, then."
                
                if Tanaka == 1:
                    jump Tanaka2
                if Tanaka == 2:
                    jump Tanaka3

            "Not yet.":
                m "Not yet, sorry."
                $ ex = "happytalkce"
                k "You heard 'im~ Catch ya later, 'kay?"
                $ ex = "grin"
                tan "Meh. Sure. Hit me up whenever."
                hide tanaka with moveoutleft
                jump Hallway
    elif Tanaka == 3:
        $ tanakacheck = True
        jump tanakacheck

    elif Tanaka >= 4:
        "Work in progress"
        jump Hallway


    label TaroConf:
        $ SchoolHallway = False
        hide screen daboyz with dissolve
        hide screen KanadeButton

        if Taro == 0:
            $ didfirstntrsforgallery = True
            jump TaroFirst2
        elif Taro <= 2:
            show taro htalk at left with moveinleft
            tar "O-Oh, hello, [k]!"

            tar "Would you like to have another session today?"

            $ ex = "happytalk"

            show taro

            k "Ohh! Sounds fun! What do you think, [m]?"

            $ ex = "grin"

            "[k] glances at me, smiling."

            menu:
                "Sure":
                    m "Yeah, let's do it."
                    $ ex = "happytalkce"
                    k "Yay!"
                    $ ex = "happytalk"
                    k "Do your best teaching me again, Taro!"
                    $ ex = "grin"
                    show taro htalk
                    tar "Y-Yes, ma'am!"
                    

                    if Taro == 1:
                        jump Taro2
                    if Taro == 2:
                        jump Taro3

                "Not yet.":
                    m "Not yet, sorry, Taro."
                    $ ex = "happytalk"
                    k "Aww, okay. We'll come by if we're free later okay~?"
                    $ ex = "grin"
                    show taro htalk
                    tar "S-Sure! Feel free."
                    hide taro with moveoutleft
                    jump Hallway
        elif Taro == 3:
            $ tarocheck = True
            jump tarocheck
        
        elif Taro >= 4:
            "Work in progress"
            jump Hallway

