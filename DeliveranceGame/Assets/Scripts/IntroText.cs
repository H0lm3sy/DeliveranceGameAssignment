using System.Collections;
using TMPro;
using UnityEngine;
using UnityEngine.SceneManagement;

public class IntroText : MonoBehaviour
{
    public TMP_Text textBox;
    [TextArea(2, 5)] public string[] lines;
    public float charDelay = 0.04f;
    public string nextScene = "MainMenu";

    IEnumerator Start()
    {
        foreach (string line in lines)
        {
            textBox.text = line;
            textBox.maxVisibleCharacters = 0;
            for (int i = 0; i <= line.Length; i++)
            {
                textBox.maxVisibleCharacters = i;
                yield return new WaitForSeconds(charDelay);
            }
            // wait for a click/key, or skip with a timer
            yield return new WaitUntil(() => Input.anyKeyDown);
            yield return null;
        }
        SceneManager.LoadScene(nextScene);
    }
}