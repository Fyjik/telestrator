# Drawings you can try

[Start the glasses](../../README.md#running-it), press **Start**, then speak. Try one of these.

| Ask | Try this |
|---|---|
| “Let a butterfly come with me and leave a flower here.” | Turn around, then ask “Leave the butterfly here, too.” Try bringing the flower back or erasing just one of them. |
| “Give me a football to throw.” | Cup a hand around it and open your hand as you throw. Try twisting your wrist on the next throw. |
| “Can I conduct an orchestra?” | Raise a hand where the camera can see it. Bring it down and stop. Make a second beat, slower or stronger. Listen for the different sections as you turn. |
| “Draw a wooden violin and a bow.” Then “Can I play that?” | Move the right hand sideways to sound the next note in the phrase. Touch the body to pluck a chord. |
| “Paint me a meadow. Let my hand be the wind.” | Move a hand, then pause. Look between the layers of flowers and hills. |
| “Show me the orbits. Can I move the planets?” | Lift and lower a hand. Try stopping partway round. |

For a comparison, ask for the same pair in `watercolor` or `impressionist`. Turn and look at the curved wings edge-on. Ask for `pond` to place a flat painting of reflected light and lilies in the room. Each is a short scene command and all the parts are editable.

The watcher can choose a different answer. To try a specific drawing, ask it to use the scene named `butterfly`, `conduct`, `violin` followed by `violin-play`, `meadow` or `orbit`. The music is a short score that follows your gestures. The orbital drawing is for exploring motion. You can ask for changes as you go.

## For the watcher

Send `{"scene":"violin"}` and later `{"scene":"violin-play"}` through the usual draw tool. The second piece targets the original objects by name. Any spoken words are your own, as a line before it. When you want to invent something, the [kit](../../KIT.md) describes every part. The same objects, sounds and controls work in pictures you make from scratch.

These files are ordinary drawing commands. To add your own scene, put one drawing object in a JSON file here with a short lowercase name using letters, digits and dashes. Tell the watcher its name. A scene loads at draw time. Gesture tracking, notes and movement run on the headset after that.

We exercised these controls in Chromium with recorded camera input and simulated hands. The physical headset still needs testing for tracking, reach, sound and comfort.
