label convenwork:

    if overworld_together == False and conbini_refuse == False:
        if Tenka == 0:
            $ CityConvenience = False
            jump Tenka1

    $ inventory.earn(120)
    $ current_money = inventory.money
    "Worked today. Got 120$. I now have %(current_money)d dollars."
    $ CityConvenience = False
    stop music fadeout (5)
    hide screen journal
    jump HomeEvening


