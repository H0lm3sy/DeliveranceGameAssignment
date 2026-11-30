using UnityEngine;
using UnityEngine.SceneManagement;

public class MainMenu : MonoBehaviour
{
    public AudioSource sfxSource;
    public AudioClip clickSound;
    public AudioClip hoverSound;

    public void PlayClick()
    {
        sfxSource.PlayOneShot(clickSound);
    }

    public void PlayHover()
    {
        sfxSource.PlayOneShot(hoverSound);
    }

    public void PlayGame()
    {
        
        SceneManager.LoadScene("Intro");
    }

    public void QuitGame()
    {
        Debug.Log("Quit clicked");
    #if UNITY_EDITOR
        UnityEditor.EditorApplication.isPlaying = false;
    #else
            Application.Quit();
    #endif
    }
}