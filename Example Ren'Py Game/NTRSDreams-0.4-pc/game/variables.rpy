# Declare characters used by this game. The color argument colorizes the
# name of the character.

define k = Character("[persistent.Kanade]", color="#d64f93", image="k")
define m = Character("[persistent.Me]", color="#5348b5")
define m_nick = Character("[persistent.Nick]", color="#5348b5")

define tan = Character(name=_("Tanaka"))
define tar = Character(name=_("Taro"))
define har = Character(name=_("Haruto"))
define yu = Character(name=_("Yuuji"))

define em = Character(name=_("Emmanuel"))
define ma = Character(name=_("Mark"))

define kaz= Character(name=_("Kazuya"))

default ten = Character(name=_("Tenka"))


define anz = Character(name=_("Anzu"))
define mas = Character(name=_("Masaya"))

define fastdissolve = Dissolve(0.5)
define slowdissolve = Dissolve(1.5)
transform pop:
    linear 0.1 yoffset -25
    linear 0.1 yoffset 0
transform poppop:
    linear 0.1 yoffset -25
    linear 0.1 yoffset 0
    linear 0.1 yoffset -25
    linear 0.1 yoffset 0
transform r:
    xalign 1.27
transform c:
    xalign 0.7
transform lef:
    xalign 0.3

transform taroleft:
    xalign 0.2
    yalign 1.1

transform tanakaleft:
    xalign -0.05
    yalign 1.1


transform slightr:
    xalign 1
    xalign 0.7

transform moveleft:
    linear 1
    xalign 0.7 

transform moveright:
    linear 1 
    xalign 0.7

transform squirm:

    subpixel True 
    xpos 1.0 
    linear 0.05 xpos 0.96 
    linear 0.05 xpos 1.05 
    linear 0.06 xpos 1.0 
    xpos 1.0 

transform notification:

    subpixel True
    ypos 0.2

    block:
        linear 1.5 yoffset 5
        linear 1.5 yoffset 0
        repeat




#transform smegs
    
define flash = Fade(.25, 0, .75, color="#fff")
define flashcum = Fade(0.2, 0, 0.50, color="#fff")
define cum = Fade(0.2, 0, 0.15, color="#fff")
define coom = MultipleTransition([
    False, flashcum,
    False, cum,
    False, cum,
    True])



default persistent.Kanade = "Kanade"
default persistent.Me = "Kakuo"
default persistent.Nick = "Kakuo"

# NVL characters are used for the phone texting
#define m_nvl = Character("Me", kind=nvl, callback=Phone_SendSound)
#define k_nvl = Character("[persistent.Kanade]", kind=nvl, callback=Phone_ReceiveSound)

#define config.adv_nvl_transition = None
#define config.nvl_adv_transition = Dissolve(0.3)

## Main Menu Image/Graphic



image main_menu_animated:
    contains:
        "gui/game_menu_image1.png" with Dissolve(0.5)

        pause 4.0

        "gui/game_menu_image2.png" with Dissolve(0.5)

        pause 4.0

        "gui/game_menu_image3.png" with Dissolve(0.5)

        pause 4.0

        "gui/game_menu_image4.png" with Dissolve(0.5)

        pause 4.0

        "gui/game_menu_image5.png" with Dissolve(0.5)

        pause 4.0

        repeat

#Variables

default sprite_talk = False

default SkipIntro = False


default KanadeWithUs = False

default AnzuTalked = False

default time_day = True
default time_afternoon = False
default time_evening = False

default FirstNTRS = 0
default FirstNTRSHappened = False
default FirstTouchHappened = False
default FirstSexHappened = False
default FirstKissHappened = False
default FirstKissHappening = False
default FirstExposeHappened = False
default FirstKiss = "none"
default ParkChoices = []

# Allowances:

default AllowKiss = False
default AllowRaw = False
default AllowAlone = False

#Choice differences. Any confidence = Choices. 2+ Lenience = decide by RNG.
# $ rngnumber = renpy.random.randint(1, 2) : rng generator (Lenience choices)

default confidence = 0
default lenience = 0

default rngnumber = 0
#

default lewdness = 0
default lewdness_counter = 0

default day = 0
default day_total = 0
default DayCycle = ["School", "Afternoon", "Evening"]
default FirstTimeSchoolVisit = ["Hallway", "Bathrooms", "BathroomExt", "Classroom", "SchoolExt", "Rooftop"]
default FirstTimeAfternoon = ["Street", "Conven", "Maid", "Alley", "Love"]

default FirstTimeAfternoonAlone = ["Street", "Conven", "Maid", "Alley", "Love"]
default risacity = False

default overworld_together = True
default overworld_together_tutorial = False


### GameOpened = The variable marker for after the Kazuya event. This also marks the event for deciding whether or not you can go alone or together.
default GameOpened = False
default AmerIntroDone = False

default AllowConvenienceSmegs = False

default SchoolTutorialHappened = False
default WeekendTutorial = False
default PickConvenJob = False

### Maid Checking Stuff
default DeniedFirstMaidJob = False
default FirstMaidJob = False
default SecondMaidJob = False
default MaidSmegs = False
default Home_After_First_Maid = False

default MaidFirstWorkProposal = False

default conbini_refuse = False

## Boyz Listing

default SchoolBoys = ["Delinquents", "Hatsu", "Kazo", "Teacher", "Ashito", "Otaku"]
default Chosen_SchoolBoy = None

### DA BOIZZZZZZZZZ COUNTERS HEEEEEEREEEEEEEEEEEEEEEEEEEEE

default Kazo = 0
default Denji = 0
# If I want to pick something from the list randomly, use $ Chosen_SchoolBoy_Intro = renpy.random.choice(SchoolBoys)
# and then if I want to remove something, I use $ SchoolBoys.remove(Chosen_SchoolBoy_Intro) right after it



default AfternoonBoys = ["AV", "Businessmen", "Playboys", "UB", "StudentFromSchool", "Train Guy"]
default Chosen_Afternoon_Intro = None
# If I want to pick something from the list randomly, use $ Chosen_Afternoon_Intro = renpy.random.choice(AfternoonBoys)
# and then if I want to remove something, I use $ AfternoonBoys.remove(Chosen_Afternoon_Intro) right after it

default EveningTutorial = True

default SchoolAloneTutorial = False
default mouse_xy = (0, 0)

default condomcount = 0

default first_time_share_day_count_make_it_tuesday_only = False


## Location Variables

default SchoolHallway = False
default SchoolBthrm = False
default SchoolRoom = True
default SchoolExt = False
default SchoolBthrmInt = False
default SchoolRooftop = False

default CityMain = False
default CityConvenience = False
default CityLoveHotel = False
default CityGreen = False
default CityAlley = False
default HomeBedroom = False
default HomeLiving = False
default HomeKHome = False
default HomeKBedroom = False

default condomcheck = False
default needcondoms = False
default tarocondomcheck = False
default taroneedcondoms = False
default tanakaneedcondoms = False
default tanakacondomcheck = False

define tarofirstrun = True
define taro_got_condoms_late = False

define harutofirstrun = True
define haruto_got_condoms_late = False

default tanakafirstrun = True
default tanaka_got_condoms_late = False

#default LocationsList = [SchoolHallway, SchoolBthrm, SchoolBthrmInt, SchoolRoom, SchoolExt]

# daboiz counter

default didfirstntrsforgallery = False

default Taro = 0
default Haruto = 0
default Tanaka = 0

default Tenka = 0

default Yuuji = 0

default tarocheck = False
default harutocheck = False
default tanakacheck = False


##Checking if Yuuji is the first netorase sex to avoid mentioning other guys in the dialogue.
default YuujiFirst = False

default YuujiReAsk = False

#this is for after all of the flashback hotpast shit is finished. used in home.rpy, towards the end under the Yuuji nest.
default YuujiBegin = False
#These options are for Yuuji netorase. First option is if she can pretend she's really falling.
default Kanade_Yuuji_Hard = False
#Second option is for just keeping it straight, aka, just make her moan and cum, but not make it seem like she's dying from sex.
default Kanade_Yuuji_Soft = False
#kiss check first scene
default YuujiKissFirstSceneHappened = False

#voice

#Lazy ass solutions:

default HarutoFirstTimeTransitionClassroom = False
default afternoon_deciding = False

##Some new checks:

default sexual_favor_for_phone = False
default get_a_new_phone = False




##Colors
#{color=#1659f5} = Lewd choice
#$ rngnumber = renpy.random.randint(1, 2) rng generator (Lenience choices)

##character image composite
default outfit = "school"
default ex = "grin"

default noutfit = "Pink"
default nex = "grin"

layeredimage kanade:
    always:
        "outfits/composite test/outfits/always.png"
    
    group outfit:
        attribute outfit:
            "outfits/composite test/outfits/[outfit].png"
    group expressions:
        attribute ex:
            "outfits/composite test/expressions/[ex].png"

layeredimage nkanade:
    always:
        "outfits/composite test/outfits/always.png"
    group noutfit:
        attribute noutfit:
            "!NEW! Outfits and expressions/outfits/[noutfit].png"
    group nexpressions:
        attribute nex:
            "!NEW! Outfits and expressions/expressions/[nex].png"


###Want to add pose variety here

init python:

    # style.say_dialogue.outlines = [(2, "#5c004b")]
    # style.default.outlines = [(1, "#ffffff")]


    class Item:
        def __init__(self, name, cost):
            self.name = name
            self.cost = cost
    
    class Inventory:
        def __init__(self, money=300):
            self.money = money
            self.items = []

        def buy(self, item):
            if self.money >= item.cost:
                self.money -= item.cost
                self.items.append(item)
                return True 
            else:
                return False
            
        def earn(self, amount):
            self.money += amount

        def lose(self, amount):
            self.money -= amount

        def has_item(self, item):
            if item in self.items:
                return True
            else:
                return False
        def use_item(self, item):
            if item in self.items:
                self.items.remove(item)
        def get_item(self, item):
            if item in self.items:
                self.items.append(item)

    define.move_transitions('shortmove', 0.3 )

    def get_mouse():
        global mouse_xy
        mouse_xy = renpy.get_mouse_pos()


    #def LocationsChange():
        #global Locations
        #Locations = [True for x in Locations]
default persistent.dialogueBoxOpacity = 1.0
