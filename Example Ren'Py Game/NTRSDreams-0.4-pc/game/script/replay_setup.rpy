## Replay Gallery screen ######################################
##
## This is a simple screen that shows buttons that righteplay a scene from the game.
init python:

    maxthumbx = config.screen_width / (3 + 1)
    maxthumby = config.screen_height / (3 + 1)

    replay_page = 0

    class ReplayItem:
        def __init__(self, thumbs, replay, name):
            self.thumbs = thumbs
            self.replay = replay
            self.name = name

        def num_replay(self):
            return len(self.thumbs)

    #add replay items here format below
    #Replay_items.append(ReplayItem(["the thumbnail"], "the_label_from_code", "brief description"))
    Replay_items = []
    Replay_items.append(ReplayItem(["Rthumb1"], "wakeup", _("Waking Her Up")))
    Replay_items.append(ReplayItem(["Rthumb2"], "PrologueClassroom1", _("Flashing in the Classroom 1")))
    Replay_items.append(ReplayItem(["Rthumb3"], "prologuehomesex", _("Sex at Home 1")))
    Replay_items.append(ReplayItem(["Rthumb4"], "NightmareGBPrologue", _("Gangbang Nightmare")))
    Replay_items.append(ReplayItem(["Rthumb5"], "ContinuePark", _("Ferris Wheel")))
    Replay_items.append(ReplayItem(["Rthumb6"], "park3", _("Surrounded")))
    Replay_items.append(ReplayItem(["Rthumb7"], "prologuesex2", _("Anxious Sex at Home")))
    Replay_items.append(ReplayItem(["Rthumb8"], "prlgconfess", _("Confess")))
    Replay_items.append(ReplayItem(["Rthumb9"], "prlgdontconfess", _("Don't Confess")))
    Replay_items.append(ReplayItem(["Rthumb10"], "prlgcontinue", _("My Ex-Boyfriend")))
    Replay_items.append(ReplayItem(["Rthumb11"], "TaroFirst", _("Taro 1")))
    Replay_items.append(ReplayItem(["Rthumb12"], "Taro2", _("Taro 2")))
    Replay_items.append(ReplayItem(["Rthumb13"], "Taro3", _("Taro 3")))
    Replay_items.append(ReplayItem(["Rthumb22"], "TaroFirstSex", _("Taro 4")))
    Replay_items.append(ReplayItem(["Rthumb14"], "HarutoFirst", _("Haruto 1")))
    Replay_items.append(ReplayItem(["Rthumb15"], "Haruto2", _("Haruto 2")))
    Replay_items.append(ReplayItem(["Rthumb16"], "Haruto3", _("Haruto 3")))
    Replay_items.append(ReplayItem(["Rthumb21"], "HarutoFirstSex", _("Haruto 4")))
    Replay_items.append(ReplayItem(["Rthumb17"], "TanakaFirst", _("Tanaka 1")))
    Replay_items.append(ReplayItem(["Rthumb18"], "Tanaka2", _("Tanaka 2")))
    Replay_items.append(ReplayItem(["Rthumb19"], "Tanaka3", _("Tanaka 3")))
    Replay_items.append(ReplayItem(["Rthumb20"], "TanakaFirstSex", _("Tanaka 4")))
    Replay_items.append(ReplayItem(["Rthumb23"], "FirstNTRSAftermath", _("First Reclamation Sex")))
    Replay_items.append(ReplayItem(["Rthumb24"], "HomeSex1", _("Sex After the First NTRS")))
    Replay_items.append(ReplayItem(["Rthumb25"], "TransitionSex", _("Coming Out")))
    ##Yuuji Scenes
    Replay_items.append(ReplayItem(["Rthumb26"], "YuujiPrologue1", _("[k]'s Hotpast 1")))
    Replay_items.append(ReplayItem(["Rthumb27"], "YuujiPrologue2", _("[k]'s Hotpast 2")))
    Replay_items.append(ReplayItem(["Rthumb28"], "YuujiPrologue3", _("[k]'s Hotpast 3")))
    Replay_items.append(ReplayItem(["Rthumb29"], "Yuuji_First_Sex_Hard", _("First Sex with Yuuji (Hard path)")))
    Replay_items.append(ReplayItem(["Rthumb30"], "Yuuji_First_Sex_Soft", _("First Sex with Yuuji (Soft path)")))

    ##End Yuuji
    Replay_items.append(ReplayItem(["Rthumb31"], "Tenka1", _("Convenience Store Policy")))
    Replay_items.append(ReplayItem(["Rthumb32"], "Kazo_Alone_1", _("Kazo Alone 1")))
    Replay_items.append(ReplayItem(["Rthumb33"], "First_Maid_Job", _("Maid Day 1")))
    Replay_items.append(ReplayItem(["Rthumb34"], "Second_Maid_Job", _("Maid Day 2")))
    Replay_items.append(ReplayItem(["Rthumb35"], "Denji_Part_1", _("[k] Gets a New Phone")))

# a black background screen for the selection
image black = "#000000"

#replay thumbnails images setup defined here
image Rthumb1 = ("images/replaythumbnails/t1.png")
image Rthumb2 = ("images/Prologue/Scene3/p1 flash.png")
image Rthumb3 = ("images/Prologue/Scene4Smegs/p4 sex happytalk.png")
image Rthumb4 = ("images/Prologue/p5 gb.png")
image Rthumb5 = ("images/Prologue/Scene7 ferris/ferris mc.png")
image Rthumb6 = ("images/Prologue/Scene7 surrounded/surrounded 1.png")
image Rthumb7 = ("images/Prologue/Scene9/9 htalk.png")
image Rthumb8 = ("images/Prologue/Scene10/10 mast.png")
image Rthumb9 = ("images/Prologue/scene4 lying/lying sad.png")
image Rthumb10 = ("images/Prologue/Scene11/11 sexgrin.png")
image Rthumb11 = ("images/DABOISSMEGS/taro/1/taro1 sit lookawaygrin.png")
image Rthumb12 = ("images/DABOISSMEGS/taro/2/tar2 1.png")
image Rthumb13 = ("images/DABOISSMEGS/taro/3/tar3 5-1.png")
image Rthumb14 = ("images/DABOISSMEGS/haruto/haruto1/har1 grab lahgrin.png")
image Rthumb15 = ("images/DABOISSMEGS/haruto/2/har2 1-1.png")
image Rthumb16 = ("images/DABOISSMEGS/haruto/3/har3 2-4.png")
image Rthumb17 = ("images/DABOISSMEGS/tanaka/tanaka1/tan1 3-1.png")
image Rthumb18 = ("images/DABOISSMEGS/tanaka/2/tan2 3-1.png")
image Rthumb19 = ("images/DABOISSMEGS/tanaka/3/tan3 1-1.png")
image Rthumb20 = ("images/DABOISSMEGS/tanaka/4/tan4 6-2.png")
image Rthumb21 = ("images/DABOISSMEGS/haruto/4/har4 3-1.png")
image Rthumb22 = ("images/DABOISSMEGS/taro/4/tar4 3-18.png")
image Rthumb23 = ("images/DABOISSMEGS/after sex/first time/ft 1-1.png")
image Rthumb24 = ("images/homesmegs/1/home1 1-4.png")
image Rthumb25 = ("images/DABOISSMEGS/Transition-Kazuya/3/kaz 3-0.png")
##Yuuji Scenes
image Rthumb26 = ("images/homesmegs/Yuuji part 1/yuuji 2-1.png")
image Rthumb27 = ("images/homesmegs/Yuuji part 2/yuuji2 3-1.png")
image Rthumb28 = ("images/homesmegs/Yuuji part 3/yuuji3 5-1.png")
image Rthumb29 = ("images/DABOISSMEGS/yuuji/1/yuu1 17-4.png")
image Rthumb30 = ("images/DABOISSMEGS/yuuji/1/yuu1 18-1.png")

## End Yuuji
image Rthumb31 = ("images/DABOISSMEGS/tenka/1/6/tenka 6-1.png")
image Rthumb32 = ("images/DABOISSMEGS/kazo/1/kazo1 1-1.png")
image Rthumb33 = ("images/!Maid Cafe!/2. first job/maidjob1 1-1.png")
image Rthumb34 = ("images/!Maid Cafe!/3. second job/maidjob2 1-1.png")
image Rthumb35 = ("images/DABOISSMEGS/denji/1/de1 1-1.png")
