label daycycle:
#Start with the home

    
    $ outfit = "athome"
    scene bg bedroom with fade 
    
    if day == 1:
        show screen centeredbox(_("Monday"))
        pause
        hide screen centeredbox  

    elif day == 2:
        show screen centeredbox(_("Tuesday"))
        pause
        hide screen centeredbox  

    elif day == 3:
        show screen centeredbox(_("Wednesday"))
        pause
        hide screen centeredbox  
    
    elif day == 4:
        show screen centeredbox(_("Thursday"))
        pause
        hide screen centeredbox  

    elif day == 5:
        show screen centeredbox(_("Friday"))
        pause
        hide screen centeredbox  
    
    elif day == 6:
        show screen centeredbox(_("Saturday"))
        pause
        hide screen centeredbox  
    
    elif day == 7: 
        show screen centeredbox(_("Sunday"))
        pause
        hide screen centeredbox 
        
    $ day += 1
    $ day_total += 1

    ##Events that happen immediately after the day starts goes here:
    
    if day >= 6 and get_a_new_phone == False and GameOpened:
        jump got_a_new_phone

    else:
        pass
    
    if day >= 6 and get_a_new_phone and sexual_favor_for_phone:
        jump Denji_Part_1
    else: 
        pass

    

    $ rngnumber = renpy.random.randint(1, 3)

    if rngnumber == 1:

        $ ex = "angrytalk"
        
        show kanade outfit ex at center with dissolve

        k "GRAAH WHERE ARE MY CLOTHES?!"

        $ ex = "mad"

        m "I keep telling you to be more organized. . ."

        "With that, our day begins."
    
    elif rngnumber == 2:

        $ ex = "sadbigsigh"

        show kanade outfit ex at center with dissolve

        k "Hwaaaah~ Good morning. . ."

        m "Mornin', [k]. C'mon, I'll make you something nice."

        $ ex = "happytalkce"

        k "Yaaaay~"

        "With that, our day begins."
    
    elif rngnumber == 3:

        $ ex = "happytalkce"

        show kanade outfit ex at center with dissolve

        k "Good morning!"        

        $ ex = "grin"

        m "Mornin'."

        $ ex = "happytalk"

        k "C'mon! Let's go! We gotta make it quick!"

        $ ex = "grin"

        "With that, our day begins."


    #Scene of Kanade changing

    if GameOpened == False and Haruto == 4 and Taro == 4 and Tanaka == 4 and day <= 5:
        jump TransitionEvent


    if day == 7:

        $ day = 1
        jump weekendcycle

    else:
        jump schoolcycle

    

##SchoolCycle
label schoolcycle:
    $ rngnumber = renpy.random.randint(1,3)
    $ time_evening = False
    $ time_day = True
    #Start with afterschool chat from kanade

    scene bg classroom day with fade   
    play music vibe2
    $ outfit = "school"

    if GameOpened and day_total >= 8 and AmerIntroDone == False and AnzuTalked and day < 7:
        jump AmericaBoiIntro
    
    show screen centeredbox(_("{color=#fff}After School"))
    pause
    hide screen centeredbox
    $ ex = "neutral"

    show kanade outfit ex at right with dissolve
    if SchoolTutorialHappened == False:
        
        "Tutorial: \nYou may now go around and explore. You can ask [k] to hook up with guys or, after a point, let her go off on her own. You may also skip to the afternoon portion by leaving the school."
        $ SchoolTutorialHappened = True
        jump Classroom
    
    

    if GameOpened and AnzuTalked == False:
        jump talkwithanzu

    else:
        if rngnumber == 1:
            $ ex = "happytalkce"

            k "Ahh~ Nice short day~"
            $ ex = "happytalk"
            k "Let's go!"
        elif rngnumber == 2:
            $ ex = "sadbigsigh"
            k "Haaaa, these classes take forever!!"
            $ ex = "happytalk"
            k "Let's get out of here already!"
        else:
            $ ex = "talk"
            k "Today wasn't so bad, huh?"
            $ ex = "happytalk"
            k "Let's go!"
        
        $ ex = "neutral"

        "Alright. What should we do?"

        if GameOpened and overworld_together_tutorial == False:
            $ overworld_together_tutorial = True
            "Tutorial:{w} Now that the secret is out, you feel more confident in letting [k] be a little more free. {i}For now, there are no available events in the school for this update{/i}"

        

        if GameOpened:
            "Should I be with [k] or let her go on her own?"
            menu:
                "Be with [k].":

                    $ overworld_together = True

                    jump Classroom

                "Go alone.":

                    jump DayCycleAloneDecisionMaking


                    #hide kanade

                    #$ overworld_together = False
                    #jump Classroom    
        

        jump Classroom
label weekendcycle:
    $ rngnumber = renpy.random.randint(1,3)
    $ time_evening = True
    $ time_day = False
    #Start with afterschool chat from kanade

    scene bg city street with fade   
    play music vibe2
    $ outfit = "Afternoon"

    show screen centeredbox(_("{color=#000000}Midday"))
    pause
    hide screen centeredbox
    $ ex = "neutral"

    

    show kanade outfit ex at right with dissolve
    if WeekendTutorial == False:
        
        "Tutorial:"
        
        "It is now the weekend. Feel free to explore the city. There may be unique events only available during these days."
        $ WeekendTutorial = True
        jump Street

    else:
        $ ex = "talk"
        k "It's such a nice day out, isn't it?"
        $ ex = "happytalk"
        k "Let's go!"
        
        $ ex = "neutral"

        "Alright. What should we do?"

    

        

        if lewdness >= 500:
            "Should I be with [k] or let her go on her own?"
            menu:
                "Be with [k].":
                    jump Street

                "Go alone.":
                    jump Street
        

        jump Street
    ##Here we change stuff in the location labels for first time viewing. Introducing guys, etc.

label Classroom:
    if overworld_together:
        jump classroom_together
    else:
        jump classroom_alone


label Hallway:
    if overworld_together:
        jump hallway_together
    else:
        jump hallway_alone


label Bathrooms:
    if overworld_together:
        jump bathroom_together
    else:
        jump bathroom_alone
    
label BathroomInt:
    if overworld_together:
        jump bathroomint_together
    else:
        jump bathroomint_alone
    
label Rooftop:
    if overworld_together:
        jump rooftop_together
    else:
        jump rooftop_alone
    
label Outside:
    if overworld_together:
        jump outside_together
    else:
        jump outside_alone
    

label OutsideConfirmation:
    "Should we leave already?"
    menu:        
        "Yes.":
            if GameOpened:
                $ afternoon_deciding = True
                jump lovehotelcheck 
            else:
                jump lovehotelcheck
            
        "Not yet.":
            jump Outside
label OutsideConfirmationAlone:
    "Should I just leave already?"
    menu:
        "Yes.":
            jump lovehotelcheck
        "Not yet.":
            jump Outside


    
    #show screen TalkButtons
    $ SchoolExt = True
    call screen LocationSwitch1
    window hide
    $ renpy.pause(hard=True)

###Afternoon Cycle/City Cycle
#################################################################################################################
############################################################################################################################
#####################################################################################################################

label lovehotelcheck:
    play music vibe2
    if day_total == 4:
        jump risacity
    
    elif afternoon_deciding:
        $ outfit = "afternoon"
        $ ex = "neutral" 
        scene bg city street 
        show kanade outfit ex at right   
        with fade
        

        play music vibe3
        
        
        jump afternoon_decide
    else:
        $ outfit = "afternoon"
        $ ex = "neutral" 
        
        scene bg city street 
        show kanade outfit ex at right  
        with fade 
        jump street_together

label Street:
    
    if overworld_together:
        jump street_together  
    else:
        jump street_alone      
    
label Convenience:
    if overworld_together:
        jump convenience_together
    else:
        jump convenience_alone

    #tenka and wakana  


# \/ Now Maid Cafe
label Green:
    if overworld_together:
        jump maid_together
    else:
        jump maid_alone
    
label Alley:
    if overworld_together:
        jump alley_together
    else:
        jump alley_alone
    
label LoveHotel:
    if overworld_together:
        jump lovehotel_together
    else:
        jump lovehotel_alone
    
label HomeEveningConfirmation:
    if overworld_together:
        "Should we head home?"
    else:
        "Should I call [k] and head home?"
    menu:
        "Yes":
            hide screen KanadeButton
            stop music fadeout (5)
            $ time_afternoon = False
            $ time_evening = True
            hide screen journal
            jump HomeEvening

        "Not yet":
            jump Street















    
    






