using UnityEngine;

public class CollisionDetection : MonoBehaviour
{

    public WeaponController wc;   // drag the gunContainer's WeaponController here
    public int damage;

    private void OnTriggerEnter(Collider other)
    {
        if (wc == null || !wc.isAttacking) return;

        if (other.CompareTag("Enemy"))
        {
            Debug.Log(other.name);

            Animator enemyAnim = other.GetComponent<Animator>();
            if (enemyAnim != null) enemyAnim.SetTrigger("Hit");

           
        }
    }
}