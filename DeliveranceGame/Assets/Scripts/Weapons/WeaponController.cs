using UnityEngine;
using UnityEngine.InputSystem;
using System.Collections;

public class WeaponController : MonoBehaviour
{
    public GameObject axe;
    public Collider weaponCollider;

    public bool CanAttack = true;
    public float attackCooldown = 1.0f;
    public bool isAttacking = false;

    private void Start()
    {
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

        Animator anim = axe.GetComponent<Animator>();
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