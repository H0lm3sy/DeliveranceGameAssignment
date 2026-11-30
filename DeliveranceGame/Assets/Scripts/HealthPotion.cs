using UnityEngine;
using UnityEngine.InputSystem;

public class HealthPotion : MonoBehaviour
{
    public float healAmount = 25f;
    public AudioClip pickupSound;

    private PlayerHealth playerInRange;

    private void OnTriggerEnter(Collider other)
    {
        PlayerHealth player = other.GetComponentInParent<PlayerHealth>();
        if (player != null)
        {
            playerInRange = player;
            if (PromptUI.Instance != null) PromptUI.Instance.ShowPickup("Press E to use");
        }
    }

    private void OnTriggerExit(Collider other)
    {
        PlayerHealth player = other.GetComponentInParent<PlayerHealth>();
        if (player != null && player == playerInRange)
        {
            playerInRange = null;
            if (PromptUI.Instance != null) PromptUI.Instance.HidePickup();
        }
    }

    private void Update()
    {
        if (playerInRange == null || Keyboard.current == null) return;

        if (Keyboard.current.eKey.wasPressedThisFrame)
        {
            // Don't waste the potion if health is already full
            if (playerInRange.currentHealth >= playerInRange.maxHealth) return;

            playerInRange.Heal(healAmount);

            if (PromptUI.Instance != null) PromptUI.Instance.HidePickup();

            if (pickupSound != null)
                AudioSource.PlayClipAtPoint(pickupSound, transform.position);

            Destroy(gameObject);
        }
    }
}