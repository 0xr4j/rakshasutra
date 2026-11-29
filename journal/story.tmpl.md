# Mini and the Listening Lamps

*The whole of Rakshasutra, told as a story a child can follow.*

> This is a made-up story about a design that has not been built yet. Mini, her Dadi and everyone else in it are invented. The numbers in it are real outputs of the project's model, and each one says whether it was **calculated** (worked out with a formula) or **simulated** (played out many times on a computer). For the same ideas written formally, read [the guide](GUIDE.md).

---

## Chapter 1. The longest night walk

Mini was six years old, and she had never been awake so late.

She and her Dadi, her grandmother, were climbing a mountain path at night with thousands of other pilgrims. The path started at a place called **Banganga**, low down in the valley, and climbed for many kilometres to a temple near the top called the **Bhawan**. Above that it climbed again, to **Bhairon Ghati**, more than two kilometres above the sea.

The path was full of lamps, bells and people singing. It was also full of something that worried Dadi a lot: **crowds**. About 9.5 million pilgrims walk this kind of path every year. On a festival night, people stand shoulder to shoulder.

"Hold my hand and never let go," said Dadi.

Mini nodded. But six-year-old hands get tired.

## Chapter 2. Why nothing usual can help

Dadi's son, Mini's Papa, had once asked: "If a child gets lost on the path, why can't we just find her phone? Or use one of those trackers you stick on a bag?"

Here is what the people who designed Rakshasutra found. On a path like this, four ordinary things break every tracker you can buy:

1. **The phone network does not work well.** On festival days so many people use it that it jams, and in the folds of the mountain there is no signal at all. A tracker that needs the internet goes silent.
2. **The entry card only works at gates.** Every pilgrim gets a card at the start, like a ticket. A card reader can only see a card a few steps away from it. Between gates, kilometres apart, the card says nothing.
3. **There are long steel roofs.** Much of the path is covered with tin sheds so that pilgrims stay dry. Steel is very good at blocking radio waves. Under it, a GPS cannot see the sky.
4. **Phones are not allowed near the temple.** Pilgrims leave their phones in lockers before the holiest part. So even if a lost child is found, nobody can phone her family.

So the designers asked a different question. Not "how do we track a phone?" but "**how can the path itself notice a child?**"

## Chapter 3. The red thread

At the bottom of the hill, at the Banganga counter, a helper tied a soft red band around Mini's wrist. It looked a bit like a *raksha sutra*, the protective thread that people tie on each other's wrists in India. That is where the project gets its name: **Rakshasutra**, the thread that protects.

Inside the band there was a tiny computer, a tiny radio and a flat round battery like a coin.

The helper also clipped a small tag onto Dadi's bag. "This is the **parent tag**," she said. "It belongs with Mini's band."

Then she put both of them on a flat pad on the counter. The pad listened to the band for a moment and told the **control room**, an office further up the mountain with big screens and guards, that this band and this tag belong to the same family.

"That's it," said the helper. "You don't need to switch anything on."

## Chapter 4. The band whispers a secret name

Mini's band did one simple thing, over and over, all night: it **called out**. Every 0.8 seconds, it sent a very short radio message using **Bluetooth**, the same kind of radio that wireless earphones use.

The message was only **15 bytes** long. That is about as much as fifteen letters on a page.

But here is the clever part. The band did not shout "I am Mini!". If it did, anyone with a phone could follow Mini up the mountain, and that would be dangerous. Instead, the band shouted a **secret name**, a jumble of letters and numbers like `3fa2c1d0`. And every **15 minutes** it changed the secret name to a completely new jumble.

How does anyone know the jumble means Mini? When the band was made, it was given its own **secret key**, a bit like a password that only the band and the control room know. The band mixes the key with a clock that counts up every 15 minutes, using a kind of maths called **AES-CMAC**, and out comes the secret name for that quarter of an hour. The control room has the same key and the same counting, so it can work out every name the band will ever use. Nobody else can.

> **For curious readers.** A stranger listening along the path hears `3fa2c1d0`, then fifteen minutes later `8b07e4a2`, then `c15d93f0`. There is nothing to show that they are the same band. The control room, which has the key, sees "Mini, Mini, Mini".

The message also carries a small **signature** at the end, four bytes called the **MIC**. It works like a wax seal on a letter. If a mischief-maker tried to send a fake message pretending to be Mini's band, the seal would be wrong, and the control room would throw the message away.

A few other things are hidden inside the message, scrambled with the key so that only the control room can read them: whether the battery is getting low, and whether the button has been pressed. Only one thing is left unscrambled, on purpose: the **SOS** sign. You will see why later.

## Chapter 5. The listening lamps

All along the path stood **poles**, like lamp posts. In the model of this path there are **{{PolesTotal}}** of them along {{TrekKm}} km of track. Each pole carried a little box with two radios.

- The first radio **listened** for wristbands, under the tin roof where the people are.
- The second radio **talked to the hills**, using a kind of radio called **LoRa** that can reach a few kilometres with very little power. Its little antenna poked up through the roof, towards a **gateway** on a hilltop. The gateway passed messages on to the control room.

This is the trick the designers call "**use both sides of the roof**". Under the steel, Bluetooth can hear the pilgrims. Above the steel, LoRa can reach the hills. (In the model, the steel roof would cost about {{GiBle}} dB of signal if the Bluetooth radio were on the wrong side. That is a lot: it would cut the signal to a tiny fraction.)

Now, a pole hears Mini's band about 75 times a minute. If it told the control room every single time, the radio sky would be jammed in minutes, just like the phone network. So the pole is polite. It says it **only once**:

> "Band `3fa2c1d0` has **arrived** at pole 131."

It writes down up to **25 new arrivals** and sends them together, every 15 seconds, like a teacher sending one attendance sheet instead of shouting each child's name.

And once a minute, the pole sends a tiny **"who is still here"** note, only **64 bytes** long, whether there are five people or five hundred around it. You can read how that works in Chapter 8.

## Chapter 6. The fork in the path

At a place called **Adhkuwari**, halfway up, the path splits into two tracks, one through **Sanjichhat** and one through **Himkoti**. Both lead to the temple, but between them there is a whole hillside.

It was very crowded at the fork. Mini let go of Dadi's hand for just a moment to wave at a monkey. When she turned back, she followed a lady in a shawl that looked like Dadi's. It was not Dadi. Mini was on the Sanjichhat track. Dadi was on the Himkoti track.

They did not know it yet.

## Chapter 7. The map that measures like a pilgrim

Up in the control room, the computer, called the **server**, was keeping a map of the path. It knew where every pole stood.

Pole 131 said: "Band `3fa2c1d0` arrived." The server worked out the secret name: *that is Mini.*
A pole on the other track said: "Band `91be...` arrived." The server worked that out too: *that is Dadi's tag.*

Here is something the designers had to get right. If you measure in a straight line, like a crow flying, the two poles were not very far apart. But to walk from one to the other you would have to go all the way down to the fork and back up again. So the server measures distance **along the path**, the way a pilgrim would walk it. Two poles with numbers next to each other can be {{BranchExample}} km apart on foot!

When Mini and Dadi were more than **200 metres apart along the path**, and stayed that way for **30 seconds** to make sure it was not a mistake, the screen lit up:

> **SEPARATION · family 0421**

In the computer's practice runs, this happened a middle ("median") time of **{{SepMedianThirty}} seconds** after a family split up *(simulated)*.

Why wait 30 seconds? Because sometimes a pole's message gets lost in the radio crowd. Then the server might think that Mini is still at the last pole while Dadi has moved on, and shout "separation!" when there isn't one. Waiting half a minute stops most of those false alarms. It does not stop all of them, so the designers say a separation alert should mean "**go and look**", not "**emergency**".

## Chapter 8. The pole's box of 512 ticks

How does a pole say "who is still here" in only 64 bytes, even when hundreds of people are under its roof?

Imagine a sheet of paper with **512 little boxes** on it. (64 bytes are exactly 512 tiny on-off switches, called bits.) For every band the pole can hear, it uses two simple recipes to pick **three boxes**, and ticks them. Then it sends the whole sheet.

When the server wants to know "is Mini still at pole 131?", it works out Mini's three boxes and looks. If even **one** of them is empty, Mini is **definitely gone**. If all three are ticked, she is **probably still there**.

"Probably" because, with lots of people, other bands may have ticked Mini's three boxes by chance. With 50 bands at a pole this happens only about {{BloomFifty}}% of the time; with 100 bands, about {{BloomHundred}}% *(calculated)*. This clever sheet is called a **Bloom filter**. It can say "yes" by mistake but never "no" by mistake.

The server uses it to notice when someone has walked away from a pole even if the "arrived" message from the next pole got lost. That is how it avoids many false alarms.

## Chapter 9. Help is on the way

When the separation alert came up, three things happened.

1. **The guards were told where to look.** The server named the pole where Mini was last heard. In the practice runs, that pole was a median **{{LocErrMed}} metres** from where the walker really was *(simulated)*. Mostly that is because poles stand about {{DepSpacing}} m apart on the tracks: you can only know someone is "near this pole".
2. **The poles near Mini called her band.** The server sent a short, signed **wake message** to the poles around Mini, and they broadcast it. When Mini's band heard it, it buzzed and flashed, so a guard nearby would notice the child whose wrist was buzzing. At first this was slow, because the band only listened for a tiny moment every 4 seconds without knowing when the message would come: about {{WakeMedian}} seconds. So the designers changed it. Now, right after each time the band calls out, it listens for half a blink, and a pole with a message for it answers at that exact moment. The message arrives in a middle time of about **{{CmdMedian}} seconds** *(simulated)*, and the battery lasts just as long.
3. **Dadi's tag knew too.** Dadi's tag also listens for Mini's band directly. If it misses the band several times in a row, it beeps by itself, without any network at all. (The first version listened at random moments and would have beeped by mistake almost all the time. The fix: Mini's band sends a tiny "I'm here" tick every {{SyncInterval}} seconds, exactly on time, and Dadi's tag wakes up only for each tick. Now it would beep by mistake about once in a thousand hours, and it uses almost no battery.)

## Chapter 10. The red button

Mini's band had one button. A grown-up had shown her: "If you are lost and scared, **hold this button**."

Mini held it.

Now the band changed. Instead of calling every 0.8 seconds, it called **every 0.2 seconds**, and it set the one sign that is never hidden: **SOS**. That is why the SOS sign is left unscrambled. The poles have no keys, so they cannot read the scrambled parts. But they can see the SOS sign, and when they see it, they **drop everything else** and send that message first.

Several poles heard her at once. If they had all sent at exactly the same moment, their messages could have crashed into each other in the air. So each pole waits a tiny random moment, between 0 and {{SosJitterMs}} milliseconds, before sending.

At the control room, the server checked the wax seal, the signature. It was really Mini's band. Up came the **priority alarm**.

How fast? In the practice runs, a median of **{{SosMedian}} seconds** from button to screen. With one pole sending, **{{SosFour}}%** of alarms arrived within 4 seconds; when three poles heard the button, **{{SosFourThree}}%** did *(simulated)*.

What if a mischief-maker with a gadget tries sending hundreds of fake SOS messages to cause panic? Each one fails the seal check and is thrown away. And if a lot of fakes arrive at one pole, the control room gets a different alert: "**someone is sending fake SOS messages near pole so-and-so**".

## Chapter 11. Two kinds of help

Let us go back a few minutes, to Dadi on the other track.

When Dadi noticed that the small hand was gone, she did what the helper at the counter had shown her: she **held the button on her own tag** for two seconds. The control room knew that this tag belongs to an adult, so it understood her message as "**I have lost my child**". It did not send the guards to Dadi, who was fine. It sent them to **where Mini was last heard**, and told Mini's band to buzz, so the guard could spot the right wrist in the crowd.

When Mini pressed her own button, the opposite happened. The guard went to Mini, and **Dadi's tag buzzed**, so she knew her granddaughter had called for help.

On the way down, something else happened. Dadi felt dizzy on the steps and sat down. She held the button once (that means **help**) and then, after letting go, **held it again** (that means **medical**). The first hold sent a guard at once. The second added a **medical team**. The word "medical" travels hidden inside the scrambled part of the message, so a stranger nearby could only see that someone needed help, not that an old lady was unwell.

And if someone falls and cannot press anything? The band feels the bump. If its wearer then lies still for {{EmStill}} seconds, it buzzes for {{EmCancel}} seconds, saying "are you all right?". A press means "I'm fine". No press, and it calls for medical help by itself. (Nobody has tested this on real falls yet; the designers say so plainly.)

What if nobody answers? If no guard post accepts the call within {{EmEscalate}} seconds, the next posts are sent; a minute after that, the person in charge of the control room is told. And when a guard does accept, Mini's band shows a light that means **help is coming**.

The designers worked out how long it takes until a helper is actually **standing beside** the person who pressed. The radio part takes less than a second. Almost all the rest is **someone walking** through the crowd. With guard posts every kilometre, a guard arrives in a middle time of about **{{EmGuardMin}} minutes** *(simulated)*. With posts every 500 metres, about **{{EmGuardHalfMin}} minutes**. So the most important thing for fast help is not clever radios. It is **where the guards stand**.

## Chapter 12. Together again

A guard with a handheld screen walked to pole 131. There, under the lamp, was a small girl in a red thread holding a button, with tears on her face.

"Are you Mini?" said the guard. "Your Dadi is looking for you."

A few minutes later, Dadi came hurrying down the Himkoti track and around to the Sanjichhat side, and held Mini so tightly that Mini squeaked.

Nobody had needed a phone. Nobody had needed the internet in the valley. And nobody listening along the path could have known that the jumbles of letters belonged to a lost little girl.

## Chapter 13. How long does the coin last?

"Will the band run out?" Mini asked on the way down.

The battery is a coin cell about the size of a big button. In the model, with the long-range kind of Bluetooth, it lasts about **{{LifeWarmCoded}} months** in warm weather and about **{{LifeColdCoded}} months** in the cold *(calculated)*. With the shorter-range kind, much longer. Cold makes batteries weak, so the designers also checked that the buzzer would not make the band switch itself off on a freezing night. They found it would, unless a small part called a capacitor is added, and they wrote that down too.

## Chapter 14. The honest part

This is the most important chapter.

**Rakshasutra has not been built yet.** It is a careful plan, with a computer model, a lot of maths and {{Ntests}} automatic tests that check the code does what the plan says. But nobody has yet tied a band on a real child on a real mountain.

The designers also did something brave. They wrote a first version of their plan, then **checked their own numbers** with open computer code that anyone can run. They found that some of their first numbers were wrong. They counted **{{AuditTotal}}** numbers that could be checked, and they lit a lamp for each one. After four rounds of strict review, **{{NowSettled}}** of them are settled: they stand, or they have been corrected, or the design has been fixed. **{{NowOpen}}** are still waiting for a real measurement.

The biggest question still open is a simple one: **how far does a wristband's radio really reach under a steel roof, in a crowd?** The model says about {{RangeCoded}} m with the long-range radio, but that depends on things nobody has measured yet. Until someone stands under a real tin shed with a real band and measures it, that number is a careful guess.

That is how good science works. You say what you know, how you know it, and what you don't know yet.

## Words to remember

| Word | What it means in this story |
|---|---|
| **Wristband** | The red band on Mini's wrist. It calls out a secret name. |
| **Parent tag** | The small tag on Dadi's bag that belongs with Mini's band. |
| **Pole** | A post along the path that listens for bands and passes messages on. |
| **Bluetooth** | Short-range radio, used between the band and the pole. |
| **LoRa** | Long-range, low-power radio, used between the pole and the hilltop gateway. |
| **Gateway** | A radio on a hilltop that collects pole messages for the control room. |
| **Control room / server** | The office and computer that know the keys and the map. |
| **Secret key** | Like a password only the band and the control room know. |
| **Rolling ID** | The secret name that changes every 15 minutes. |
| **Signature (MIC)** | The wax seal that proves a message really came from the band. |
| **Bloom filter** | The sheet of 512 boxes that says who is still near a pole. |
| **SOS** | The one sign left unscrambled, so poles can send it first. |
| **Help / medical / fall** | The three kinds of emergency, hidden inside the scrambled part of the message. |
| **Guard post** | A place along the path where guards wait to be sent. |
| **Median** | The middle value: half the practice runs were faster, half slower. |
| **Calculated / simulated** | Worked out with a formula / played out many times on a computer. |

*Want to see it move? The [website](https://0xr4j.github.io/rakshasutra/) has the story in pictures, and the [explorer](https://0xr4j.github.io/rakshasutra/explorer.html) lets you build a real signed message in your browser.*
