using System.Collections;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;
using TMPro;

public class IntroScene : MonoBehaviour
{
    public TMP_Text introText;
    public string nextScene = "GameScene";
    public float charDelay = 0.04f;
    public float pauseBetweenLines = 1.5f;

    [Header("Typing Audio")]
    public AudioSource typeSource;
    public AudioClip[] typeClips;       // one or more short blips
    [Range(1, 5)] public int soundEveryNChars = 2;
    public float minPitch = 0.95f;
    public float maxPitch = 1.05f;
    [Range(0f, 1f)] public float typeVolume = 0.6f;

    [TextArea(3, 10)]
    public string[] lines;

    bool skipLine;

    void Start()
    {
        StartCoroutine(PlayIntro());
    }

    void Update()
    {
        if (Keyboard.current != null && Keyboard.current.escapeKey.wasPressedThisFrame)
        {
            SceneManager.LoadScene(nextScene);
            return;
        }

        bool keyPressed = Keyboard.current != null && Keyboard.current.anyKey.wasPressedThisFrame;
        bool mouseClicked = Mouse.current != null && Mouse.current.leftButton.wasPressedThisFrame;
        bool gamepadPressed = Gamepad.current != null && Gamepad.current.buttonSouth.wasPressedThisFrame;
        bool screenTapped = Touchscreen.current != null && Touchscreen.current.primaryTouch.press.wasPressedThisFrame;

        if (keyPressed || mouseClicked || gamepadPressed || screenTapped)
        {
            skipLine = true;
        }
    }

    void PlayTypeSound()
    {
        if (typeSource == null || typeClips == null || typeClips.Length == 0) return;

        AudioClip clip = typeClips[Random.Range(0, typeClips.Length)];
        typeSource.pitch = Random.Range(minPitch, maxPitch);
        typeSource.PlayOneShot(clip, typeVolume);
    }

    IEnumerator PlayIntro()
    {
        foreach (string line in lines)
        {
            introText.text = "";
            skipLine = false;
            int charCount = 0;

            foreach (char c in line)
            {
                if (skipLine)
                {
                    introText.text = line;
                    break;
                }

                introText.text += c;

                if (!char.IsWhiteSpace(c))
                {
                    charCount++;
                    if (charCount % soundEveryNChars == 0)
                    {
                        PlayTypeSound();
                    }
                }

                yield return new WaitForSeconds(charDelay);
            }

            skipLine = false;
            yield return new WaitForSeconds(pauseBetweenLines);
        }

        SceneManager.LoadScene(nextScene);
    }
}