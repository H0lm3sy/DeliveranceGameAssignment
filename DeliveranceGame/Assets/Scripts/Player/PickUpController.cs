using UnityEngine;
using UnityEngine.InputSystem;

public class PickUpController : MonoBehaviour
{
    public CollisionDetection axeScript;
    public WeaponController weaponController;   // the one on gunContainer
    public Rigidbody rb;
    public BoxCollider bc;
    public Transform player, gunContainer, fpsCam;

    public float pickUpRange;
    public float dropForwardForce, dropUpwardForce;

    public bool equipped;
    public static bool slotFull;

    [Header("Held Pose (relative to gunContainer)")]
    public Vector3 heldPosition = Vector3.zero;
    public Vector3 heldRotation = Vector3.zero;   // Euler angles
    public Vector3 heldScale = Vector3.one;

    [Header("Audio")]
    public AudioClip swingClip;

    [Header("UI")]
    public string pickupPrompt = "Press E to use";

    // Tracks whether THIS weapon is currently showing the pickup prompt,
    // so we only talk to the UI when the state changes
    private bool _promptShown = false;

    private void Start()
    {
        if (equipped)
        {
            slotFull = true;
            AttachToHand();
        }
        else
        {
            axeScript.enabled = false;
            rb.isKinematic = false;
            bc.isTrigger = false;

            Animator a = GetComponentInChildren<Animator>();
            if (a != null) a.enabled = false;
        }
    }

    private void Update()
    {
        if (Keyboard.current == null) return;

        float distance = (player.position - transform.position).magnitude;

        // Show the prompt only when this weapon can actually be picked up
        bool canPickUp = !equipped && !slotFull && distance <= pickUpRange;
        UpdatePrompt(canPickUp);

        if (canPickUp && Keyboard.current.eKey.wasPressedThisFrame)
        {
            PickUp();
        }

        if (equipped && Keyboard.current.qKey.wasPressedThisFrame)
        {
            Drop();
        }
    }

    private void UpdatePrompt(bool show)
    {
        if (show == _promptShown) return;
        _promptShown = show;

        if (PromptUI.Instance == null) return;

        if (show) PromptUI.Instance.ShowPickup(pickupPrompt);
        else PromptUI.Instance.HidePickup();
    }

    private void OnDisable()
    {
        // Don't leave the prompt stuck on screen if this weapon is disabled/destroyed
        UpdatePrompt(false);
    }

    private void PickUp()
    {
        equipped = true;
        slotFull = true;
        UpdatePrompt(false);
        AttachToHand();
    }

    // Shared by Start (pre-equipped) and PickUp
    private void AttachToHand()
    {
        transform.SetParent(gunContainer);
        transform.localPosition = heldPosition;
        transform.localRotation = Quaternion.Euler(heldRotation);
        transform.localScale = heldScale;

        rb.isKinematic = true;
        bc.isTrigger = true;

        axeScript.enabled = true;
        weaponController.Equip(gameObject);
    }

    private void Drop()
    {
        equipped = false;
        slotFull = false;

        transform.SetParent(null);

        weaponController.Unequip();

        rb.isKinematic = false;
        bc.isTrigger = false;

        Rigidbody playerRb = player.GetComponent<Rigidbody>();
        if (playerRb != null) rb.linearVelocity = playerRb.linearVelocity;

        rb.AddForce(fpsCam.forward * dropForwardForce, ForceMode.Impulse);
        rb.AddForce(fpsCam.up * dropUpwardForce, ForceMode.Impulse);

        float random = Random.Range(-1f, 1f);
        rb.AddTorque(new Vector3(random, random, random) * 10);

        axeScript.enabled = false;
    }
}