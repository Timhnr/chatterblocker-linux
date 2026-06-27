# chatterblocker-linux
Linux keyboard chatter blocker for faulty mechanical keyboards.  The tool reads one physical keyboard through `evdev`, grabs it so applications no longer see the raw broken events, and writes a filtered virtual keyboard through `uinput`. Fast duplicate key presses for the same key are dropped.
