

    ###################################################################################



label decidenextday:
    if SkipIntro:
        $ SkipIntro = False
        jump HomeEvening
        
    if SchoolTutorialHappened:
        jump lovehotelcheck

    else:
        jump HomeEvening

label FirstChecks:
    jump decidenextday




###options for first time that weren't the first option picked

label TaroFirst2:
    $ ex = "happytalk"
    k "Hi Taro!"
    $ ex = "neutral"

    show taro htalk at left with moveinleft

    tar "O-Oh, hello, [k]!"

    tar "Did you want to start our tutoring sessions?"

    show taro

    "[k] looks at me."

    menu:
        "Yes":

            $ ex = "happytalk"
            k "Let's do it!" 

            jump TaroFirst           

        "Not yet":
            $ ex = "happytalk"
            k "Ah, sorry, gimme a sec, 'kay?"

            show taro htalk

            tar "S-Sure. Just let me know when you're free."

            hide taro with moveoutleft

            jump Hallway

label HarutoFirst2:
    $ ex = "neutral"

    show haruto htalk at left with moveinleft

    har "Yo, [k]!! We've got cleanup duty today. What do you say? You ready?"

    show haruto

    "[k] looks at me."

    menu:
        "Let's do it.":
            m "Go ahead, [k]."

        "Not yet.":

            $ ex = "happytalkce"
            k "Not yet, 'kay~"
            $ ex = "grin"
            show haruto talk
            har "O-Okay, sure."
            hide haruto with moveoutleft
            jump Classroom
#label TanakaFirst2:


