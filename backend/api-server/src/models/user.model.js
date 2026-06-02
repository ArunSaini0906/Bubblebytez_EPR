export default class User {

  constructor(id, name, email, password_hash) {
    this.id = id;
    this.name = name;
    this.email = email;
    this.password_hash = password_hash;
  }

}