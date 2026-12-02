label convenience_alone:
    $ current_money = inventory.money
    $ CityConvenience = True
    show bg conven with dissolve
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