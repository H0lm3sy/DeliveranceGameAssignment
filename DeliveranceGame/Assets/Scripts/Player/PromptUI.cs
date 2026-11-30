using UnityEngine;
using TMPro;

public class PromptUI : MonoBehaviour
{
    public static PromptUI Instance { get; private set; }

    public TextMeshProUGUI promptText;
    public string dropMessage = "Press Q to drop weapon";

    private string _pickupMessage;
    private bool _holdingWeapon;

    private void Awake()
    {
        Instance = this;
        Refresh();
    }

    public void ShowPickup(string message)
    {
        _pickupMessage = message;
        Refresh();
    }

    public void HidePickup()
    {
        _pickupMessage = null;
        Refresh();
    }

    public void SetHoldingWeapon(bool holding)
    {
        _holdingWeapon = holding;
        Refresh();
    }

    private void Refresh()
    {
        if (promptText == null) return;

        if (!string.IsNullOrEmpty(_pickupMessage))
        {
            promptText.text = _pickupMessage;
            promptText.gameObject.SetActive(true);
        }
        else if (_holdingWeapon)
        {
            promptText.text = dropMessage;
            promptText.gameObject.SetActive(true);
        }
        else
        {
            promptText.gameObject.SetActive(false);
        }
    }
}