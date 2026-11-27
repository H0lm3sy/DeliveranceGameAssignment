using UnityEngine;
using UnityEngine.SceneManagement;
using System.Collections;

public class PlayerHealth : MonoBehaviour
{
    public float maxHealth = 100f;
    public float currentHealth;

    [Header("Audio")]
    public AudioSource audioSource;
    public AudioClip hit;
    public AudioClip dead;
    public float restartDelay = 1.5f;

    private bool _isDead = false;

    private void Awake()
    {
        currentHealth = maxHealth;
    }

    public void TakeDamage(float amount)
    {
        if (_isDead) return;

        currentHealth -= amount;
        Debug.Log("Player health: " + currentHealth);

        if (currentHealth <= 0f)
        {
            Die();
        }
        else
        {
            audioSource.PlayOneShot(hit);
        }
    }

    private void Die()
    {
        _isDead = true;
        audioSource.PlayOneShot(dead);

        // disable movement so the player can't walk around while the sound plays
        var controller = GetComponent<StarterAssets.FirstPersonController>();
        if (controller != null) controller.enabled = false;

        StartCoroutine(RestartAfterDelay());
    }

    private IEnumerator RestartAfterDelay()
    {
        yield return new WaitForSeconds(restartDelay);
        SceneManager.LoadScene(SceneManager.GetActiveScene().buildIndex);
    }
}