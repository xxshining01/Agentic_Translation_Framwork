label lovehotel_alone:
    $ CityLoveHotel = True
    show bg lovehotelint with dissolve

    if "Love" in FirstTimeAfternoonAlone:

        "It feels lonely to be around here by myself."

        "But maybe someday I can find some guys who would want to fuck [k] by myself. . ."

        ". . ."

        "Someday, of course. . ."

        $ FirstTimeAfternoonAlone.remove("Love")

    call screen LocationSwitch1
    window hide
    
    $ renpy.pause(hard=True)