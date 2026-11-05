using UnityEngine;
using UnityEngine.InputSystem;

public class PickUpController : MonoBehaviour
{
    public CollisionDetection axeScript;
    public Rigidbody rb;
    public BoxCollider bc;
    public Transform player, gunContainer, fpsCam;

    public float pickUpRange;
    public float dropForwardForce, dropUpwardForce;

    public bool equipped;
    public static bool slotFull;

    private Vector3 originalScale;

    private void Awake()
    {
        originalScale = transform.localScale;
    }

    private void Start()
    {

        if (!equipped)
        {
            axeScript.enabled = false;
            rb.isKinematic = false;
            bc.isTrigger = false;
        }

        if (equipped)
        {
            axeScript.enabled = true;
            rb.isKinematic = true;
            bc.isTrigger = true;
            slotFull = true;
        }
    }

    private void Update()
    {
        if (Keyboard.current == null) return;

        Vector3 distanceToPlayer = player.position - transform.position;

        if (!equipped && distanceToPlayer.magnitude <= pickUpRange
            && Keyboard.current.eKey.wasPressedThisFrame && !slotFull)
        {
            PickUp();
        }

        if (equipped && Keyboard.current.qKey.wasPressedThisFrame)
        {
            Drop();
        }
    }

    private void PickUp()
    {
        equipped = true;
        slotFull = true;

        transform.SetParent(gunContainer);
        transform.localPosition = Vector3.zero;
        transform.localRotation = Quaternion.Euler(Vector3.zero);
        transform.localScale = originalScale;

        rb.isKinematic = true;
        bc.isTrigger = true;

        axeScript.enabled = true;
    }

    private void Drop()
    {
        equipped = false;
        slotFull = false;

        transform.SetParent(null);

        rb.isKinematic = false;
        bc.isTrigger = false;

        rb.linearVelocity = player.GetComponent<Rigidbody>().linearVelocity;

        rb.AddForce(fpsCam.forward * dropForwardForce, ForceMode.Impulse);
        rb.AddForce(fpsCam.up * dropUpwardForce, ForceMode.Impulse);

        float random = Random.Range(-1f, 1f);
        rb.AddTorque(new Vector3(random, random, random) * 10);

        axeScript.enabled = false;
    }
}