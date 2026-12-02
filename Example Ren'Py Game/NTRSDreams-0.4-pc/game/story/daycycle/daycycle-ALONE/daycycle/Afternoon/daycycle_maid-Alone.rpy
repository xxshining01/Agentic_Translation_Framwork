label maid_alone:
    $ CityGreen = True
    show bg maidcafe with dissolve

    if "Maid" in FirstTimeAfternoonAlone:

        "This is the place [k] works at, isn't it?"

        "Hmm, maybe I can see her working by herself one day."

        "Would be even better if she was 'servicing' a customer."

        "Maybe I can ask her to do that someday."

        $ FirstTimeAfternoonAlone.remove("Maid")

    if FirstMaidJob:
        "Should I go visit and see if [k]'s working?"
        
        menu:
            "Yes":
                $ CityGreen = False
                stop music fadeout 2
                jump Second_Maid_Job
            "No.":
                pass

    call screen LocationSwitch1
    window hide
    
    $ renpy.pause(hard=True)
