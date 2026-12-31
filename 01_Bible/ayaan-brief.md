# Ayaan character brief: APPROVED 31 December 2026

- Age: 6
- Hair: soft, rounded short dark hair with a gentle fringe. No tuft on top (tuft removed at owner's request, 31 Dec 2026).
- Head: wears a white knitted tupi (prayer cap) over his hair; a strip of fringe shows below it (owner's request, 31 Dec 2026).
- Top colour: deep teal
- Personality: curious, energetic, funny, big-hearted
- Face: large expressive eyes, rounded cheeks, warm memorable smile
- Overall: premium, soft, rounded 3D storybook-toy look, recognisable to children aged 3–9

Status: brief approved. The 2D concept sheet is a rough placeholder; the 3D model supersedes it.
Not yet approved: skin tone, eye colour and final outfit details (to be set during modelling and shown for approval).

## Style rule (31 Dec 2026, applies to all characters)
Characters look like real human children and adults, as a gentle cartoon, so children feel connected.
Human proportions, lightly stylised (slightly larger head and eyes). Real nose, lips, ears, neck, hands. Natural hair, everyday clothes. Nothing extravagant.
UPDATE 31 Dec 2026: owner chose the soft cartoon look of head test v04 instead of a realistic human base, because children attach more to it. Cartoon head and big expressive eyes, human-child features, everyday clothes, nothing extravagant. Head test v06 (v04 cartoon face with a white tupi) is the current reference. The v02 MakeHuman-styled test was also set aside. The MPFB human base (human_v01) is set aside.

## Outfit (31 Dec 2026)
Deep teal panjabi (knee-length tunic) with long sleeves, mandarin collar, front placket with small gold buttons and a darker teal hem border; white pyjama trousers; white trainers. A t-shirt version (body v02) is kept as an alternative.

## Rig v01 (31 Dec 2026)
File: 02_Characters/Ayaan/TLM_CHR_Ayaan_rig_v01.blend (built by 12_Scripts/ayaan_rig_v01.py).
- Skeleton "Ayaan_rig": hips, spine, neck, head, upper_arm/forearm/hand .L/.R, thigh/shin/foot .L/.R. Body is one mesh weighted to it; head and face follow the head bone.
- Face dials (custom properties on Ayaan_rig): mouth_smile_big, mouth_frown, mouth_flat, mouth_sheepish, mouth_open_wide, mouth_open_o, brow_raise_L/R, brow_worried, brow_frown, lid_close_L/R.
- Expression presets saved as actions marked as assets: TLM_Ayaan_EXP_neutral, happy, excited, curious, surprised, sad, sheepish, laughing, sleepy.
- Known issue: "laughing" closed eyes show a ring; needs a proper closed-eye shape.

## Rig v02 (31 Dec 2026)
File: 02_Characters/Ayaan/TLM_CHR_Ayaan_rig_v02.blend (12_Scripts/ayaan_rig_v02.py). Supersedes rig v01.
- New dial eye_happy_closed: closed happy eyes (^ ^). Laughing now uses it.
- Open mouth shows teeth and tongue.
- Body pose presets (actions marked as assets): TLM_Ayaan_POSE_wave, TLM_Ayaan_POSE_dua, TLM_Ayaan_POSE_walk.
- Known issues: closed-eye lids show a faint round outline; dua palms face outwards rather than up; panjabi skirt does not follow the legs (blocks sitting poses).

## Voice (31 Dec 2026)
Owner chose ElevenLabs library voice "Bholu – Cute, Innocent Kids Character" (voice_id 5krdMTA5HonvWAlY2vSx), model eleven_v4, speaking Bengali. Starter plan (commercial licence). Pilot line 01 generated: 8.56 s.
Note: Bholu is a Hindi-made voice; check Bengali pronunciation. Fallback: design a custom Bengali boy voice.
