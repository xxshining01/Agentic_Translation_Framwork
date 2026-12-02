label convenience_together:
    
    $ current_money = inventory.money
    $ CityConvenience = True
    show bg conven behind kanade with dissolve
    show screen KanadeButton
    
    if "Conven" in FirstTimeAfternoon:
        jump CombFirst
        
    if PickConvenJob == False:
        hide screen KanadeButton
        "Worker" "Yo man. You here for the job? Or just to buy some stuff?"

        menu: 
            "I wanna ask about the job.":
                m "Yeah, I'm ready to ask. You still have openings?"

                jump jobpickup1

            "Just buy stuff.":

                jump convenshop1

            "Just looking around":
                m "Just looking around."

                show screen KanadeButton

    else:
        hide screen KanadeButton
        "What should I do?"
        
        menu:
            "I'm here to work.":
                jump convenwork
            
            "I'm here to shop.":
                jump convenshop1
                jump convenshop2

            "Head back":
                $ CityConvenience = False
                jump Street
            
        
    
    show screen LocationSwitch1
    window hide
    
    $ renpy.pause(hard=True)

label convenshop1:
    $ condomscost = condoms.cost
label convenshop2:

    menu:
        "Buy condoms ($20)":
            if inventory.buy(condoms):
                
                $ current_money = inventory.money
                $ condomcount += 1
                "-$20. %(current_money)d dollars remaining"
                jump Convenience

        "Nevermind":
            
            jump Convenience

label fallthrough:
    "Not enough money. . ."

    if CityConvenience:
        jump Convenience
