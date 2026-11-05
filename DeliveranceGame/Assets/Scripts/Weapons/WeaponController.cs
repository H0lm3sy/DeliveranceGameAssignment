using UnityEngine;
using UnityEngine.InputSystem;
using System.Collections;

public class WeaponController : MonoBehaviour
{
    private GameObject axe;
    private Collider weaponCollider;
    private Animator anim;

    public bool CanAttack = true;
    public float attackCooldown = 1.0f;
    public bool isAttacking = false;

    private void Start()
    {
        // First child of the object this script is on
        axe = transform.GetChild(0).gameObject;

        // Finds the collider on the axe, or on any of its children
        weaponCollider = axe.GetComponentInChildren<Collider>();

        // Cache the animator too so you're not calling GetComponent every attack
        anim = axe.GetComponent<Animator>();

        weaponCollider.enabled = false;
    }

    void Update()
    {
        if (Mouse.current.leftButton.wasPressedThisFrame && CanAttack)
        {
            SwordAttack();
        }
    }

    public void SwordAttack()
    {
        isAttacking = true;
        CanAttack = false;

        anim.SetTrigger("Attack");

        EnableWeaponCollider();

        StartCoroutine(ResetAttackCooldown());
    }

    public void EnableWeaponCollider()
    {
        weaponCollider.enabled = true;
    }

    public void DisableWeaponCollider()
    {
        weaponCollider.enabled = false;
    }

    IEnumerator ResetAttackCooldown()
    {
        StartCoroutine(ResetAttackBool());

        yield return new WaitForSeconds(attackCooldown);
        CanAttack = true;
        DisableWeaponCollider();
    }

    IEnumerator ResetAttackBool()
    {
        yield return new WaitForSeconds(1.0f);
        isAttacking = false;
    }
}