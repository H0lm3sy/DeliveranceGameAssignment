using System.Collections;
using TMPro;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;
#if ENABLE_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif

/// <summary>
/// Deliverance opening text sequence.
/// Features: fade in/out, typewriter with punctuation pauses, typing sounds,
/// blinking prompt, click-to-complete line, Esc to skip, background crossfade,
/// slow zoom/drift, ambient wind, title card with music sting, async scene load.
/// </summary>
public class IntroSequence : MonoBehaviour
{
    [System.Serializable]
    public class IntroLine
    {
        [TextArea(2, 5)] public string text;
        [Tooltip("Seconds to wait after typing if Require Key Press is off.")]
        public float holdAfter = 1.5f;
        [Tooltip("Optional. Crossfades to this background when the line starts.")]
        public Sprite background;
    }

    [Header("Story")]
    public IntroLine[] lines = new IntroLine[]
    {
        new IntroLine { text = "The world didn't end all at once." },
        new IntroLine { text = "It faded. Slowly. Quietly. Until almost no one was left." },
        new IntroLine { text = "These are the final days." },
        new IntroLine { text = "You live alone with your father, one of the last people you have left." },
        new IntroLine { text = "Somewhere far from here, there is a place called Alexandria." },
        new IntroLine { text = "The last safe settlement on Earth." },
        new IntroLine { text = "Between you and it, a stretch of infected territory. Silent. Watching." },
        new IntroLine { text = "Stay quiet. Stay hidden. Keep moving." },
    };

    [Header("UI References")]
    public TMP_Text textBox;
    public CanvasGroup textGroup;
    public TMP_Text promptText;            // "Press any key to continue"
    public TMP_Text skipHintText;          // "Hold Esc to skip" (optional)
    public Image backgroundImage;          // optional
    public CanvasGroup backgroundGroup;    // optional (on same object as backgroundImage)
    public CanvasGroup fadeOverlay;        // full-screen black Image with CanvasGroup
    public CanvasGroup titleGroup;         // contains title + subtitle (optional)

    [Header("Typewriter")]
    public float charDelay = 0.04f;
    public float commaPause = 0.15f;
    public float sentencePause = 0.4f;
    public int soundEveryNChars = 2;
    public bool requireKeyPress = true;

    [Header("Fades")]
    public float openingFade = 2.5f;
    public float lineFade = 0.6f;
    public float backgroundFade = 1.5f;
    public float closingFade = 2f;

    [Header("Camera-style motion on background")]
    public float zoomAmount = 0.12f;       // 0.12 = zoom to 112%
    public float zoomDuration = 90f;
    public Vector2 driftPerSecond = new Vector2(-2f, 1f);

    [Header("Audio")]
    public AudioSource typeSource;
    public AudioClip typeClip;
    public AudioSource ambientSource;      // looping wind
    public float ambientVolume = 0.5f;
    public AudioSource musicSource;
    public AudioClip titleSting;

    [Header("Title Card")]
    public float titleHold = 5f;

    [Header("Next Scene")]
    public string nextScene = "Cabin";

    bool ending;
    bool skipTyping;
    Vector3 bgStartPos;
    float bgTime;

    // ---------- Input helpers (work with old or new Input System) ----------
    bool AnyPressedThisFrame()
    {
#if ENABLE_INPUT_SYSTEM
        bool key = Keyboard.current != null && Keyboard.current.anyKey.wasPressedThisFrame;
        bool click = Mouse.current != null && Mouse.current.leftButton.wasPressedThisFrame;
        return key || click;
#else
        return Input.anyKeyDown;
#endif
    }

    bool EscapeHeld()
    {
#if ENABLE_INPUT_SYSTEM
        return Keyboard.current != null && Keyboard.current.escapeKey.isPressed;
#else
        return Input.GetKey(KeyCode.Escape);
#endif
    }

    // ---------- Setup ----------
    void Start()
    {
        if (textGroup) textGroup.alpha = 0;
        if (promptText) promptText.alpha = 0;
        if (titleGroup) titleGroup.alpha = 0;
        if (backgroundGroup) backgroundGroup.alpha = 0;
        if (fadeOverlay) { fadeOverlay.alpha = 1; fadeOverlay.blocksRaycasts = false; }
        if (skipHintText) skipHintText.alpha = 0.35f;
        if (ambientSource) { ambientSource.loop = true; ambientSource.volume = 0; ambientSource.Play(); }
        if (backgroundImage) bgStartPos = backgroundImage.rectTransform.localPosition;

        if (promptText) StartCoroutine(BlinkPrompt());
        StartCoroutine(Sequence());
    }

    float skipHeldTime;

    void Update()
    {
        // Hold Esc for 1 second to skip the whole intro
        if (!ending && EscapeHeld())
        {
            skipHeldTime += Time.unscaledDeltaTime;
            if (skipHintText) skipHintText.alpha = 1f;
            if (skipHeldTime >= 1f)
            {
                StopAllCoroutines();
                StartCoroutine(EndSequence());
            }
        }
        else
        {
            skipHeldTime = 0;
            if (skipHintText && !ending) skipHintText.alpha = 0.35f;
        }

        // Slow zoom and drift on the background
        if (backgroundImage && !ending)
        {
            bgTime += Time.unscaledDeltaTime;
            float t = Mathf.Clamp01(bgTime / zoomDuration);
            float scale = 1f + zoomAmount * t;
            backgroundImage.rectTransform.localScale = new Vector3(scale, scale, 1f);
            backgroundImage.rectTransform.localPosition =
                bgStartPos + (Vector3)(driftPerSecond * bgTime);
        }
    }

    // ---------- Main flow ----------
    IEnumerator Sequence()
    {
        // Fade in from black, bring in the wind
        if (ambientSource) StartCoroutine(FadeAudio(ambientSource, ambientVolume, openingFade * 1.5f));
        yield return Fade(fadeOverlay, 0f, openingFade);
        yield return new WaitForSecondsRealtime(0.8f);

        foreach (IntroLine line in lines)
        {
            // Background crossfade
            if (line.background && backgroundImage && backgroundGroup)
                StartCoroutine(SwapBackground(line.background));

            textBox.text = line.text;
            textBox.maxVisibleCharacters = 0;
            textBox.ForceMeshUpdate();

            yield return Fade(textGroup, 1f, lineFade);
            yield return Typewriter();

            // Wait for the player (or auto-advance)
            if (requireKeyPress)
            {
                if (promptText) promptText.gameObject.SetActive(true);
                yield return null; // swallow the keypress that may have skipped typing
                while (!AnyPressedThisFrame()) yield return null;
                if (promptText) promptText.gameObject.SetActive(false);
            }
            else
            {
                yield return new WaitForSecondsRealtime(line.holdAfter);
            }

            yield return Fade(textGroup, 0f, lineFade);
            yield return new WaitForSecondsRealtime(0.4f);
        }

        // Title card
        if (backgroundGroup) yield return Fade(backgroundGroup, 0f, 1.5f);
        if (musicSource && titleSting) musicSource.PlayOneShot(titleSting);
        if (titleGroup) yield return Fade(titleGroup, 1f, 2f);
        yield return new WaitForSecondsRealtime(titleHold);

        yield return EndSequence();
    }

    IEnumerator Typewriter()
    {
        int total = textBox.textInfo.characterCount;
        skipTyping = false;

        for (int i = 1; i <= total; i++)
        {
            // Click or key finishes the line instantly
            if (i > 1 && AnyPressedThisFrame())
            {
                textBox.maxVisibleCharacters = total;
                yield break;
            }

            textBox.maxVisibleCharacters = i;
            char c = textBox.textInfo.characterInfo[i - 1].character;

            if (!char.IsWhiteSpace(c) && i % Mathf.Max(1, soundEveryNChars) == 0)
                PlayTypeSound();

            float wait = charDelay;
            if (c == ',' || c == ';' || c == ':') wait += commaPause;
            else if (c == '.' || c == '!' || c == '?' || c == '\u2026') wait += sentencePause;

            // Waiting in small steps lets us react to a keypress mid-pause
            float timer = 0;
            while (timer < wait)
            {
                if (AnyPressedThisFrame())
                {
                    textBox.maxVisibleCharacters = total;
                    yield break;
                }
                timer += Time.unscaledDeltaTime;
                yield return null;
            }
        }
        textBox.maxVisibleCharacters = total;
    }

    IEnumerator EndSequence()
    {
        ending = true;
        if (skipHintText) skipHintText.alpha = 0;
        if (promptText) promptText.alpha = 0;

        if (ambientSource) StartCoroutine(FadeAudio(ambientSource, 0f, closingFade));
        if (musicSource) StartCoroutine(FadeAudio(musicSource, 0f, closingFade));

        AsyncOperation op = SceneManager.LoadSceneAsync(nextScene);
        op.allowSceneActivation = false;

        yield return Fade(fadeOverlay, 1f, closingFade);

        while (op.progress < 0.9f) yield return null;
        op.allowSceneActivation = true;
    }

    // ---------- Polish helpers ----------
    void PlayTypeSound()
    {
        if (!typeSource || !typeClip) return;
        typeSource.pitch = Random.Range(0.92f, 1.08f);
        typeSource.PlayOneShot(typeClip, Random.Range(0.6f, 1f));
    }

    IEnumerator BlinkPrompt()
    {
        while (true)
        {
            if (promptText && promptText.gameObject.activeSelf)
                promptText.alpha = 0.25f + Mathf.PingPong(Time.unscaledTime * 0.8f, 0.75f);
            yield return null;
        }
    }

    IEnumerator SwapBackground(Sprite next)
    {
        if (backgroundGroup.alpha > 0.01f)
            yield return Fade(backgroundGroup, 0f, backgroundFade * 0.5f);
        backgroundImage.sprite = next;
        bgTime = 0; // restart the zoom for each new image
        yield return Fade(backgroundGroup, 0.6f, backgroundFade); // dimmed so text stays readable
    }

    IEnumerator Fade(CanvasGroup group, float target, float duration)
    {
        if (!group) yield break;
        float start = group.alpha;
        float t = 0;
        while (t < duration)
        {
            t += Time.unscaledDeltaTime;
            group.alpha = Mathf.Lerp(start, target, Mathf.SmoothStep(0, 1, t / duration));
            yield return null;
        }
        group.alpha = target;
    }

    IEnumerator FadeAudio(AudioSource src, float target, float duration)
    {
        float start = src.volume;
        float t = 0;
        while (t < duration)
        {
            t += Time.unscaledDeltaTime;
            src.volume = Mathf.Lerp(start, target, t / duration);
            yield return null;
        }
        src.volume = target;
    }
}