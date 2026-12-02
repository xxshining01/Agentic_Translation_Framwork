###TO DO:
#Do the whole daily sequence:
#Start in the morning. Go to school. Do introductions for every potential partner, which is like five or so. 
    #Like, a quick rundown. Kinda like what i did with daboys
#After school, go to the city. Same thing here. 
    #Encounter with UB
    #Encounter with playboys
    #encounter with old businessmen
    #Porno guy
    # AND Convenience store offering a job (Only MC)
    # Maid cafe (MC and Kanade)
    # And lewd job (Just Kanade, MC stumbles on it or she invites him)
#Then go back home

## Christmas event: Santa bikini, red, babydoll, fur, see through. Potensh event with fake santa

# SAVE THIS
# ♡

# The script of the game goes in this file.

label start:

    
    
    python: 
            inventory = Inventory()
            parktickets = Item(_("Superland Tickets"), 200)
            parkpic = Item(_("Picture"), 30)
            parkdogs = Item(_("Hot Dogs"), 30)
            condoms = Item(_("Box of Condoms"), 20)

            #clothes



    stop music fadeout 1.0

    ## TEMPORARY:
    #jump testing3

    $ Chosen_Afternoon_Intro = renpy.random.choice(AfternoonBoys)

    
    "All characters presented in this story are 18 and above."

    $ persistent.Kanade = renpy.input(_("{color=#ffffff}Please choose your girlfriend's name"), _("Kanade"), length=15, exclude=" 0123456789+=,.?!<>{}[]").strip() or _("Kanade")
    $ persistent.Me = renpy.input(_("{color=#ffffff}Please choose your name"), _("Kakuo"), length=15, exclude=" 0123456789+=,.?!<>{}[]").strip() or _("Kakuo")
    
    #"Would you like [k] to call you by any nicknames?"

    #menu:
        #"Yes":  
            #$ persistent.Nick = renpy.input("Please choose your nickname", "Dummy", length=15, exclude=" 0123456789+=,.?!<>{}[]").strip() or "Kakuo"

        #"No":
            #jump .reallystart

    label .reallystart:

# The game starts here.
    "Would you like to skip the intro? (Recommended for returning players)"

    menu:
        "Yes":
            $ SkipIntro = True
            $ inventory.lose(260)
            $ current_money = inventory.money

            menu:
                "Did you save [k] immediately in the park?"
                "Yes":
                    $ confidence += 1
                "No":
                    $ lenience += 1
            
            menu:
                "Did you confess your fetish?"
                "Yes":
                    $ confidence += 1
                "No":
                    $ lenience += 1
            
            menu:
                "Will you let [k] kiss other men?"
     
                "Yes":
                    $ AllowKiss = True
                "No":
                    $ AllowKiss = False

            menu:
                "Who is [k]'s first partner?"

                "Taro":
                    $ FirstNTRS = 1
                
                "Haruto":
                    $ FirstNTRS = 2

                "Tanaka":
                    $ FirstNTRS = 3
            
            "Please enjoy"

            jump prologue1
        "No":
            "Please enjoy"
            jump prologue1

    label testing:

        $ time_day = True
        show kanade outfit ex at center

        show screen arrow

        "OKAY LET'S DO SOME TESTING."

        $ lewdness += 10

        "Pick a fit:"

        "I have [lewdness] now."

        menu:
            "School":
                $ outfit = "school"
            
            "Afternoon":
                $ outfit = "afternoon"

        "If you chose school, it's school"

        "if you chose afternoon, it's afternoon"

        $ outfit = "school"

        "But now we'll force it to be school"

        $ ex = "grin"

        "with a grin!"

        $ outfit = "afternoon"

        "Now afternoon!"

        $ ex = "happytalk"

        "With happy talk!"

        show kanade outfit ex at center, pop

        "Now pop!"

        $ ex = "angry"

        "how about some anger!!"

        "testing done"

        jump testing2

        label testing3:

            #Phone example below \/ ######

            # "Hi"

            # window hide
            # scene black

            # $ reset_phone_data()

            # $ phone_start()
            
            # show screen phone_ui

            # $ switch_channel_view("kanade_dm")

            # $ disable_phone_menu_switch = True

            # $ send_phone_message("[k]", "hey, hey, hey, moron! Open your phone! <emoji_sob>", "kanade_dm", 3)
            # $ send_phone_message(phone_config["phone_player_name"], "What...?", "kanade_dm")
            # $ send_phone_message("[k]", "images/Photo Shots/phone_test.png", "kanade_dm", 2)
            # $ send_phone_message("[k]", "you like that? <emoji_heart>", "kanade_dm", 3)
            # $ send_phone_message(phone_config["phone_player_name"], "the fuck!?","kanade_dm" )

            # pause
            # hide screen phone_ui
            
            # window show

            # "The hell is her problem?"

            # show screen phone_ui
            # $ send_phone_message("[k]", "i asked him to take a photo, buuut i think i didn't it'd be this good lmao.", "kanade_dm")
            # $ send_phone_message("[k]", "soooo?", "kanade_dm")

            # $ phone_end()

    

        





        







   
    
  
