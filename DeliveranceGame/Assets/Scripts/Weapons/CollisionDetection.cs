using UnityEngine;

public class CollisionDetection : MonoBehaviour
{
    public WeaponController wc;

    public int damage;

    private void OnTriggerEnter(Collider other)
    {
        if(other.tag == "Enemy" && wc.isAttacking)
        { 
            Debug.Log(other.name);
            other.GetComponent<Animator>().SetTrigger("Hit");

           

        }
       

    }
}
